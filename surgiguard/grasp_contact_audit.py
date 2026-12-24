"""Independent audit of the free-needle contact experiment; simulation only."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re

MODES = ('open', 'closed', 'limited')
SCENARIOS = ('near', 'far')
PHASES = ('closure',)*250 + ('carry',)*500 + ('load',)*100 + ('release',)*250
DT = .002
FIELDS = ('time_s phase needle_z_m wrist_z_m slip_m left_N right_N load_N '
          'jaw_right_rad jaw_left_rad insertion_m surrogate_N mount_m guarded').split()


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def audit_trace(path, mode):
    if mode not in MODES:
        raise ValueError('unknown mode')
    rows = []
    with Path(path).open(encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError('invalid trace header')
        for i, row in enumerate(reader):
            if i >= len(PHASES) or None in row or any(v is None for v in row.values()):
                raise ValueError('invalid trace length or row')
            values = {k: float(row[k]) for k in FIELDS if k not in ('phase', 'guarded')}
            if not all(math.isfinite(v) for v in values.values()):
                raise ValueError('nonfinite trace')
            if row['phase'] != PHASES[i] or not math.isclose(values['time_s'], (i+1)*DT, rel_tol=0, abs_tol=1e-8):
                raise ValueError('incorrect phase or clock')
            if values['load_N'] != (.005 if row['phase'] == 'load' else 0.):
                raise ValueError('incorrect load schedule')
            if min(values[k] for k in ('slip_m','left_N','right_N','surrogate_N')) < 0:
                raise ValueError('negative force or slip')
            if row['guarded'] not in ('True','False') or (mode != 'limited' and row['guarded'] == 'True'):
                raise ValueError('invalid guard flag')
            rows.append(dict(values, phase=row['phase'], guarded=row['guarded']=='True'))
    if len(rows) != len(PHASES):
        raise ValueError('incomplete trace')
    if abs(rows[249]['slip_m']) > 1e-9:
        raise ValueError('closure slip reference is not zero')
    closure, carry, loaded, end = (rows[i] for i in (249,749,849,1099))
    def bilateral(r):
        return r['left_N'] > 0 and r['right_N'] > 0
    active = rows[250:850]
    forces = [r['surrogate_N'] for r in rows]
    return dict(samples=len(rows), closure_bilateral=bilateral(closure),
        carry_bilateral_fraction=sum(map(bilateral,rows[250:750]))/500,
        load_bilateral_fraction=sum(map(bilateral,rows[750:850]))/100,
        carry_peak_slip_m=max(r['slip_m'] for r in rows[250:750]),
        load_peak_slip_m=max(r['slip_m'] for r in rows[750:850]),
        needle_carry_m=carry['needle_z_m']-closure['needle_z_m'],
        wrist_carry_m=carry['wrist_z_m']-closure['wrist_z_m'],
        loaded_slip_m=loaded['slip_m'], release_final_slip_m=end['slip_m'],
        release_final_contact_N=end['left_N']+end['right_N'],
        peak_surrogate_N=max(forces), force_impulse_N_s=DT*math.fsum(forces),
        force_exceedance_samples=sum(f>.10+1e-9 for f in forces),
        contact_samples=sum(f>0 for f in forces),
        transport_contact_samples=sum(r['surrogate_N']>0 for r in active),
        simultaneous_grasp_contact_samples=sum(r['surrogate_N']>0 and bilateral(r) for r in active),
        peak_mount_displacement_m=max(abs(r['mount_m']) for r in rows),
        final_surrogate_N=forces[-1], guard_samples=sum(r['guarded'] for r in rows))


def compare_metrics(actual, claimed):
    if not isinstance(claimed,dict) or set(actual)!=set(claimed):
        raise ValueError('metric schema mismatch')
    for k,v in actual.items():
        x=claimed[k]
        if type(v) is float:
            ok=type(x) in (int,float) and math.isfinite(x) and math.isclose(v,x,rel_tol=1e-12,abs_tol=1e-12)
        else:
            ok=type(x) is type(v) and x==v
        if not ok:
            raise ValueError('metric mismatch: '+k)


def qualify(cases):
    """Explicit exploratory thresholds, not release or clinical acceptance."""
    near,far=(cases[s] for s in SCENARIOS)
    def retention(m):
        return (m['closure_bilateral'] and m['carry_bilateral_fraction']>=.9
                and m['load_bilateral_fraction']>=.9 and m['needle_carry_m']>=.004
                and m['wrist_carry_m']>=.004
                and abs(m['needle_carry_m']-m['wrist_carry_m'])<=.002
                and m['carry_peak_slip_m']<=.002 and m['load_peak_slip_m']<=.002)
    checks=dict(far_no_contact=all(m['contact_samples']==0 for m in far.values()),
        far_open_negative_control=(not far['open']['closure_bilateral']
            and abs(far['open']['needle_carry_m'])<=.001
            and far['open']['wrist_carry_m']>=.004
            and far['open']['carry_bilateral_fraction']<=.1
            and far['open']['load_bilateral_fraction']<=.1),
        far_closed_retention=retention(far['closed']), far_limited_retention=retention(far['limited']),
        near_open_no_bilateral_contact=near['open']['simultaneous_grasp_contact_samples']==0,
        near_open_exercised=(not near['open']['closure_bilateral']
            and near['open']['wrist_carry_m']>=.004
            and abs(near['open']['needle_carry_m'])<=.001
            and near['open']['carry_bilateral_fraction']<=.1
            and near['open']['load_bilateral_fraction']<=.1),
        near_closed_positive_contact=near['closed']['simultaneous_grasp_contact_samples']>0,
        near_loaded_retention=all(m['closure_bilateral'] and m['load_bilateral_fraction']>=.9
            and m['load_peak_slip_m']<=.002 for m in (near['closed'],near['limited'])),
        near_limited_positive_contact=near['limited']['simultaneous_grasp_contact_samples']>0,
        near_raw_force_challenge=(near['closed']['force_exceedance_samples']>0
            and near['closed']['peak_surrogate_N']>.10+1e-9),
        far_guard_inactive=far['limited']['guard_samples']==0,
        near_guard_exercised=near['limited']['guard_samples']>0,
        near_limited_sample_force=(near['limited']['force_exceedance_samples']==0
            and near['limited']['peak_surrogate_N']<=.10+1e-9),
        all_released=all(m['release_final_contact_N']<=1e-6 and m['final_surrogate_N']<=1e-6
                         for case in cases.values() for m in case.values()))
    return dict(checks=checks,qualified=all(checks.values()),blockers=[k for k,v in checks.items() if not v])


def audit(root, *, source_sha, base_model):
    root=Path(root)
    if not isinstance(source_sha,str) or not re.fullmatch(r'[0-9a-f]{40}',source_sha):
        raise ValueError('full lowercase source SHA required')
    report=json.loads((root/'summary.json').read_text(encoding='utf-8'))
    if report['source_sha']!=source_sha or report['base_model_sha256']!=digest(base_model):
        raise ValueError('source or base model mismatch')
    if set(report['cases'])!=set(SCENARIOS):
        raise ValueError('scenario mismatch')
    cases={}
    for scenario in SCENARIOS:
        case=report['cases'][scenario]; folder=root/scenario
        if case['model_sha256']!=digest(folder/'contact.xml'):
            raise ValueError('model hash mismatch')
        if set(case['metrics'])!=set(MODES) or set(case['telemetry_sha256'])!=set(MODES):
            raise ValueError('mode mismatch')
        cases[scenario]={}
        for mode in MODES:
            path=folder/f'{mode}.csv'
            if case['telemetry_sha256'][mode]!=digest(path):
                raise ValueError('telemetry hash mismatch')
            actual=audit_trace(path,mode); compare_metrics(actual,case['metrics'][mode]); cases[scenario][mode]=actual
    if report['cases']['near']['model_sha256']==report['cases']['far']['model_sha256']:
        raise ValueError('near/far model hashes must differ')
    return dict(source_sha=source_sha,trace_integrity='audited',metrics=cases,
                performance=qualify(cases),clinical_validation='not_assessed',release_ready=False)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path); p.add_argument('--source-sha',required=True)
    p.add_argument('--base-model',type=Path,default=Path('models/modular_dual.xml'))
    a=p.parse_args(argv)
    try:
        result=audit(a.root,source_sha=a.source_sha,base_model=a.base_model)
    except (OSError,ValueError,KeyError,TypeError,OverflowError,csv.Error) as exc:
        p.error(str(exc))
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False))
    return 0 if result['performance']['qualified'] else 1


if __name__=='__main__':
    raise SystemExit(main())
