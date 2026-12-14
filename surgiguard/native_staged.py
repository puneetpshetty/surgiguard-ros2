"""Native staged experiment: rigid virtual needle, compliant sphere, synthetic sensing."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np

ORIGIN = np.array([.02, .025, .198])
DT = .01
LIMIT = .10
MODES = ('raw', 'combined')


def substeps(physics_dt):
    if not math.isfinite(physics_dt) or physics_dt <= 0:
        raise ValueError('invalid physics timestep')
    n = round(DT / physics_dt)
    if n < 1 or not math.isclose(n * physics_dt, DT, rel_tol=0, abs_tol=1e-12):
        raise ValueError('nonintegral controller clock')
    return n


def task_position(world, home):
    p, h = np.asarray(world, float), np.asarray(home, float)
    if p.shape != (3,) or h.shape != (3,) or not np.isfinite([p, h]).all():
        raise ValueError('invalid Cartesian frame')
    return p - h + ORIGIN


def inhibit_advance(velocity, force, mode):
    v = np.asarray(velocity, float).copy()
    if mode not in MODES or v.shape != (3,) or not np.isfinite(v).all() or not math.isfinite(force) or force < 0:
        raise ValueError('invalid feedback state')
    if mode == 'combined' and force >= LIMIT:
        v[2] = min(0., v[2])
    return v


def summarize(rows):
    if not rows:
        raise ValueError('empty native trace')
    # A zero-force trace is not evidence of successful contact control.
    contact_samples = sum(r['native_force_N'] > 0 for r in rows)
    contact_phase_samples = sum(r.get('phase') == 'contact' and r['native_force_N'] > 0 for r in rows)
    return dict(contact_observed=contact_samples > 0,
        contact_phase_positive_samples=contact_phase_samples,
        contact_phase_observed=contact_phase_samples > 0,
        physics_samples=len(rows),
        peak_native_force_N=max(r['native_force_N'] for r in rows),
        native_force_exceedances=sum(r['native_force_N'] > LIMIT+1e-9 for r in rows),
        positive_contact_samples=contact_samples,
        actual_boundary_violations=sum(r['clearance_m'] < -1e-9 for r in rows),
        peak_analytical_tension_N=max(r['analytical_tension_N'] for r in rows),
        tip_rmse_m=math.sqrt(math.fsum(r['tracking_error_m']**2 for r in rows)/len(rows)),
        peak_actual_speed_m_s=max(r['actual_speed_m_s'] for r in rows),
        dropout_physics_samples=sum(r['missing'] for r in rows),
        feedback_hold_samples=sum(r['feedback_hold'] for r in rows))


def run_native(mj, m, *, mode, scenario='nominal', seed=3700, ticks=700):
    from .modular_twin import HOME, KP, KD
    from .needle_task import solve_tip
    from .staged_benchmark import PHASES, SCENARIOS, ZERO, command_step, clearance
    from .stereo_geometry import tracking_benchmark
    from .tissue_surrogate import suture_tension
    if mode not in MODES or scenario not in SCENARIOS or type(seed) is not int or type(ticks) is not int or not 1 <= ticks <= 700:
        raise ValueError('invalid native experiment protocol')
    if (m.nq, m.nv, m.nu, m.nmocap) != (17,17,16,2):
        raise ValueError('expected validated passive mount model')
    n = substeps(m.opt.timestep)
    d, ref = mj.MjData(m), mj.MjData(m)
    d.qpos[:16] = HOME
    d.mocap_pos[:] = [[0,.3,.15],[0,-.3,.15]]
    mj.mj_forward(m,d)
    site = mj.mj_name2id(m,mj.mjtObj.mjOBJ_SITE,'needle_tip')
    obstacle = mj.mj_name2id(m,mj.mjtObj.mjOBJ_GEOM,'contact_surrogate')
    if min(site,obstacle) < 0:
        raise ValueError('missing contact model identifiers')
    home = d.site_xpos[site].copy()
    phases = [phase for phase,count,_ in PHASES for _ in range(count)]
    points = [target for _,count,target in PHASES for _ in range(count)]
    sigma, disturbance, drops = SCENARIOS[scenario]
    observations = tracking_benchmark(points[:ticks],fx=400.,fy=400.,cx=320.,cy=240.,baseline_m=.05,disparity_sigma_px=sigma,seed=seed)['rows']
    def measured_force():
        total = 0.
        for k in range(d.ncon):
            c = d.contact[k]
            if obstacle in (c.geom1,c.geom2):
                wrench = np.zeros(6)
                mj.mj_contactForce(m,d,k,wrench)
                total += max(0.,float(wrench[0]))
        return total
    force = measured_force()
    rows, state, previous_phase = [], ZERO, None
    for i,sample in enumerate(observations):
        phase = phases[i]
        if phase != previous_phase:
            state, previous_phase = ZERO, phase
        estimate = None if i in drops else sample['estimate_m']
        before = d.site_xpos[site].copy()
        p = task_position(before,home)
        state, v = command_step(p,state,estimate,mode=mode,tremor=disturbance*math.sin(2*math.pi*10*i*DT),phase=phase)
        v = inhibit_advance(v,force,mode)
        ref.qpos[:] = d.qpos
        ref.mocap_pos[:] = d.mocap_pos
        desired = before + DT*v
        q = d.qpos[:16].copy() if estimate is None else solve_tip(mj,m,ref,site,desired)[:16]
        feedback_hold = False
        for j in range(n):
            if mode == 'combined' and force >= LIMIT and v[2] > 0:
                q = d.qpos[:16].copy()
                feedback_hold = True
                state = ZERO
            old = d.site_xpos[site].copy()
            effort = d.qfrc_bias[:16]-d.qfrc_passive[:16]+KP*(q-d.qpos[:16])-KD*d.qvel[:16]
            d.ctrl[:] = np.clip(effort,m.actuator_ctrlrange[:,0],m.actuator_ctrlrange[:,1])
            mj.mj_step(m,d)
            mj.mj_forward(m,d)
            force = measured_force()
            actual = task_position(d.site_xpos[site],home)
            velocity = (d.site_xpos[site]-old)/m.opt.timestep
            tension = suture_tension(max(0.,actual[0]-.002),velocity[0]) if phase in ('pull','release') else 0.
            row = dict(tick=i, substep=j, phase=phase, time_s=float(d.time), missing=estimate is None,
                feedback_hold=feedback_hold, native_force_N=force, analytical_tension_N=tension,
                clearance_m=clearance(actual), tracking_error_m=float(np.linalg.norm(actual-sample['truth_m'])),
                actual_speed_m_s=float(np.linalg.norm(velocity)), mount_displacement_m=float(d.qpos[-1]),
                command_vx_m_s=float(v[0]), command_vy_m_s=float(v[1]), command_vz_m_s=float(v[2]),
                actual_x_m=float(actual[0]), actual_y_m=float(actual[1]), actual_z_m=float(actual[2]),
                contacts=int(d.ncon))
            if not all(math.isfinite(value) for value in row.values() if isinstance(value,(int,float))):
                raise RuntimeError('nonfinite native telemetry')
            rows.append(row)
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--source-sha',required=True)
    parser.add_argument('--scenario',choices=('nominal','noisy','outage'),default='nominal')
    parser.add_argument('--seed',type=int,default=3700)
    args = parser.parse_args(argv)
    if not re.fullmatch(r'[0-9a-f]{40}',args.source_sha):
        parser.error('full lowercase source SHA required')
    from .needle_mount import contact_model
    args.output.mkdir(parents=True,exist_ok=False)
    model = args.output/'contact.xml'
    mj,m = contact_model(model)
    report = dict(source_sha=args.source_sha, provenance='caller_asserted', scenario=args.scenario,
        seed=args.seed, model_sha256=hashlib.sha256(model.read_bytes()).hexdigest(),
        scope='native rigid virtual needle and compliant sphere; synthetic stereo and analytical tension',
        clinical_validation='not_assessed', metrics={}, telemetry_sha256={})
    for mode in MODES:
        rows = run_native(mj,m,mode=mode,scenario=args.scenario,seed=args.seed)
        path = args.output/f'{mode}.csv'
        with path.open('w',newline='',encoding='utf-8') as stream:
            writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
            writer.writeheader(); writer.writerows(rows)
        report['metrics'][mode] = summarize(rows)
        report['telemetry_sha256'][mode] = hashlib.sha256(path.read_bytes()).hexdigest()
    (args.output/'summary.json').write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
