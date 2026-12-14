"""Native free-needle transport on a derived articulated research model."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import numpy as np

MODES = ('open', 'closed')
DT = .002
PHASES = (('closure', 250), ('carry', 500), ('load', 100), ('release', 250))
TOTAL = sum(n for _, n in PHASES)
NEEDLE_POSITION = (-.09, 0., .142)
PAD_NAMES = ('a_jaw_right_pad', 'a_jaw_left_pad')


def build_model(source, destination):
    """Derive a new MJCF; 16 robot axes plus a free 7-qpos/6-dof needle.

    Widen only arm-A pads, enable selective needle contact, and compensate
    needle gravity to isolate retention. No weld or position constraint.
    """
    source, destination = Path(source), Path(destination)
    if source.resolve() == destination.resolve() or destination.exists():
        raise ValueError('fresh derived model path required')
    root = ET.parse(source).getroot()
    world = root.find('worldbody')
    if root.tag != 'mujoco' or world is None or root.find('equality') is not None:
        raise ValueError('unexpected base model')
    if root.find(".//body[@name='free_needle']") is not None:
        raise ValueError('needle already present')
    for name in PAD_NAMES:
        pad = world.find(f".//geom[@name='{name}']")
        if pad is None:
            raise ValueError('missing articulated pad')
        pad.set('size', '.0035 .003 .004')
        pad.set('contype', str(int(pad.get('contype', '0')) | 8))
        pad.set('conaffinity', str(int(pad.get('conaffinity', '0')) | 8))
    body = ET.SubElement(world, 'body', name='free_needle', pos=' '.join(map(str, NEEDLE_POSITION)), gravcomp='1')
    ET.SubElement(body, 'freejoint', name='needle_free')
    ET.SubElement(body, 'geom', name='free_needle_geom', type='capsule',
                  fromto='0 -.006 0 0 .006 0', size='.0027', mass='.002',
                  contype='8', conaffinity='8', friction='.6 .02 .002', rgba='.9 .9 .9 1')
    # The base keyframe has only 16 positions. The variant initializes explicitly.
    key = root.find('keyframe')
    if key is not None:
        root.remove(key)
    root.set('model', 'SurgiGuard articulated free needle research variant')
    destination.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(destination, encoding='unicode')


def phase_command(k, mode):
    """Return phase, insertion offset m, jaw angle rad, needle load N."""
    if mode not in MODES or type(k) is not int or not 0 <= k < TOTAL:
        raise ValueError('invalid experiment index or mode')
    jaw = 0. if mode == 'closed' else .3
    if k < 250:
        return 'closure', 0., jaw, 0.
    if k < 750:
        u = (k - 249) / 500
        return 'carry', .008 * (3*u*u - 2*u*u*u), jaw, 0.
    if k < 850:
        return 'load', .008, jaw, .005
    u = (k - 849) / 250
    return 'release', .008 * (1 - (3*u*u - 2*u*u*u)), .3, 0.


def relative_position(needle, wrist, rotation):
    n, w, r = np.asarray(needle,float), np.asarray(wrist,float), np.asarray(rotation,float)
    if n.shape != (3,) or w.shape != (3,) or r.shape != (3,3) or not all(np.isfinite(x).all() for x in (n,w,r)):
        raise ValueError('invalid pose')
    if not np.allclose(r.T @ r, np.eye(3), rtol=0, atol=1e-8) or not math.isclose(np.linalg.det(r),1.,abs_tol=1e-8):
        raise ValueError('invalid rotation')
    return r.T @ (n-w)


def summarize(rows):
    """Descriptive metrics; no retention claim from zero-motion controls."""
    if len(rows) != TOTAL:
        raise ValueError('incomplete trace')
    for i, row in enumerate(rows):
        phase = phase_command(i,'closed')[0]
        if row['phase'] != phase or not math.isclose(row['time_s'],(i+1)*DT,rel_tol=0,abs_tol=1e-8):
            raise ValueError('invalid trace clock or phase')
        if not all(math.isfinite(row[k]) for k in ('slip_m','needle_z_m','wrist_z_m','left_N','right_N')) or min(row['slip_m'],row['left_N'],row['right_N']) < 0:
            raise ValueError('invalid trace metric')
    closure, carry, loaded, end = rows[249], rows[749], rows[849], rows[-1]
    def bilateral(a):
        return sum(r['left_N']>0 and r['right_N']>0 for r in a)/len(a)
    return dict(samples=len(rows), closure_bilateral=closure['left_N']>0 and closure['right_N']>0,
                carry_bilateral_fraction=bilateral(rows[250:750]), load_bilateral_fraction=bilateral(rows[750:850]),
                carry_peak_slip_m=max(r['slip_m'] for r in rows[250:750]),
                load_peak_slip_m=max(r['slip_m'] for r in rows[750:850]),
                needle_carry_m=carry['needle_z_m']-closure['needle_z_m'],
                wrist_carry_m=carry['wrist_z_m']-closure['wrist_z_m'],
                loaded_slip_m=loaded['slip_m'], release_final_slip_m=end['slip_m'],
                release_final_contact_N=end['left_N']+end['right_N'])


def run(mj, model, *, mode, frame=None, contact_mount=False, target_guard=None):
    from .modular_twin import HOME, KP, KD, NAMES
    layout = (24,23,16,2) if contact_mount else (23,22,16,2)
    suffix = ('needle_free','grasp_mount_slide') if contact_mount else ('needle_free',)
    if mode not in MODES or (model.nq,model.nv,model.nu,model.nmocap)!=layout:
        raise ValueError('unexpected free needle layout or mode')
    names=tuple(mj.mj_id2name(model,mj.mjtObj.mjOBJ_JOINT,i) for i in range(model.njnt))
    if names != NAMES+suffix or not np.array_equal(model.jnt_qposadr[:16],np.arange(16)) or not np.array_equal(model.jnt_dofadr[:16],np.arange(16)) or not np.array_equal(model.actuator_trnid[:,0],np.arange(16)) or not np.allclose(model.actuator_gear[:,0],1):
        raise ValueError('unexpected joint or actuator mapping')
    if contact_mount and (model.jnt_qposadr[-1]!=23 or model.jnt_dofadr[-1]!=22):
        raise ValueError('unexpected passive mount address')
    if not math.isclose(model.opt.timestep,DT,rel_tol=0,abs_tol=1e-12):
        raise ValueError('unexpected physics clock')
    body=lambda name:mj.mj_name2id(model,mj.mjtObj.mjOBJ_BODY,name)
    geom=lambda name:mj.mj_name2id(model,mj.mjtObj.mjOBJ_GEOM,name)
    needle,wrist=body('free_needle'),body('a_wrist_yaw_frame')
    ng=geom('free_needle_geom'); right,left=map(geom,PAD_NAMES)
    if min(needle,wrist)<=0 or min(ng,right,left)<0:
        raise ValueError('missing native grasp components')
    d=mj.MjData(model); d.qpos[:16]=HOME; d.qpos[6:8]=.3
    d.mocap_pos[:]=[[0,.3,.15],[0,-.3,.15]]
    mj.mj_forward(model,d)
    def relative():
        return relative_position(d.xpos[needle],d.xpos[wrist],d.xmat[wrist].reshape(3,3))
    baseline=relative(); rows=[]
    for k in range(TOTAL):
        phase,offset,jaw,load=phase_command(k,mode)
        target=HOME.copy(); target[2]+=offset; target[6:8]=jaw
        if target_guard is not None:
            target[2] = target_guard(k, model, d, float(target[2]))
            if not math.isfinite(target[2]) or not model.jnt_range[2,0] <= target[2] <= model.jnt_range[2,1]:
                raise ValueError('invalid guarded insertion target')
        effort=d.qfrc_bias[:16]-d.qfrc_passive[:16]+KP*(target-d.qpos[:16])-KD*d.qvel[:16]
        d.ctrl[:]=np.clip(effort,model.actuator_ctrlrange[:,0],model.actuator_ctrlrange[:,1])
        d.xfrc_applied[needle,1]=load
        mj.mj_step(model,d); mj.mj_forward(model,d)
        normals=[0.,0.]
        for i in range(d.ncon):
            c=d.contact[i]
            for j,pad in enumerate((left,right)):
                if {c.geom1,c.geom2}=={ng,pad}:
                    wrench=np.zeros(6); mj.mj_contactForce(model,d,i,wrench)
                    if not np.isfinite(wrench).all(): raise RuntimeError('nonfinite wrench')
                    normals[j]+=max(0.,float(wrench[0]))
        rel=relative()
        if k==249: baseline=rel.copy()
        row=dict(time_s=float(d.time),phase=phase,needle_z_m=float(d.xpos[needle,2]),wrist_z_m=float(d.xpos[wrist,2]),
                 slip_m=float(np.linalg.norm(rel-baseline)),left_N=normals[0],right_N=normals[1],load_N=load,
                 jaw_right_rad=float(d.qpos[6]),jaw_left_rad=float(d.qpos[7]),insertion_m=float(d.qpos[2]))
        if not all(math.isfinite(x) for x in row.values() if isinstance(x,(int,float))): raise RuntimeError('nonfinite grasp telemetry')
        rows.append(row)
        if frame is not None: frame(k,model,d)
    return rows


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path); p.add_argument('--source-sha',required=True)
    p.add_argument('--model',type=Path,default=Path('models/modular_dual.xml'))
    a=p.parse_args(argv)
    if not re.fullmatch(r'[0-9a-f]{40}',a.source_sha): p.error('full lowercase source SHA required')
    import mujoco as mj
    a.output.mkdir(parents=True,exist_ok=False)
    model=a.output/'free_needle.xml'; build_model(a.model,model)
    m=mj.MjModel.from_xml_path(str(model))
    digest=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    result=dict(source_sha=a.source_sha,provenance='caller_asserted',base_model_sha256=digest(a.model),
                model_sha256=digest(model),scope='gravity-compensated free capsule on articulated synthetic jaws',
                metrics={},telemetry_sha256={},clinical_validation='not_assessed')
    for mode in MODES:
        rows=run(mj,m,mode=mode); path=a.output/f'{mode}.csv'
        with path.open('w',newline='',encoding='utf-8') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
        result['metrics'][mode]=summarize(rows); result['telemetry_sha256'][mode]=digest(path)
    (a.output/'summary.json').write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
