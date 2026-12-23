"""Run and independently audit native staged experiments; simulation only."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re

SCENARIOS = ('nominal', 'noisy', 'outage')
MODES = ('raw', 'combined')
PHASES = ('approach',)*100 + ('contact',)*200 + ('retract',)*100 + ('pull',)*200 + ('release',)*100
FIELDS = ('tick substep phase time_s missing feedback_hold native_force_N analytical_tension_N '
          'clearance_m tracking_error_m actual_speed_m_s mount_displacement_m command_vx_m_s '
          'command_vy_m_s command_vz_m_s actual_x_m actual_y_m actual_z_m contacts').split()


def digest(path):
    hasher = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(65536), b''):
            hasher.update(chunk)
    return hasher.hexdigest()


def audit_trace(path, scenario, *, validate_hold=False):
    """Validate the registered 2 ms trace and independently recompute metrics."""
    if not isinstance(scenario, str) or scenario not in SCENARIOS:
        raise ValueError('unknown scenario')
    if type(validate_hold) is not bool:
        raise ValueError('invalid feedback hold validation mode')
    forced = set(range(130,170)) | set(range(430,470)) if scenario == 'outage' else {60,61,300}
    missing = []
    force = []; tension = []; clearance = []; error = []; speed = []; hold = []
    contact_phase = 0
    previous_position = (.02, .025, .198)  # Registered native task origin.
    with path.open(newline='', encoding='utf-8') as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError('unexpected trace schema')
        for i, row in enumerate(reader):
            if reader.line_num != i + 2:
                raise ValueError(f'unexpected physical trace line at row {i+1}')
            if i >= 3500 or None in row or any(v is None for v in row.values()):
                raise ValueError(f'unexpected trace row {i+1}')
            tick, sub = divmod(i,5)
            if (row['tick'] != str(tick) or row['substep'] != str(sub)
                    or row['phase'] != PHASES[tick]):
                raise ValueError(f'trace sequence mismatch at row {i+1}')
            try:
                values = {k:float(row[k]) for k in FIELDS[3:] if k not in ('missing','feedback_hold','contacts')}
            except ValueError as exc:
                raise ValueError(f'invalid numeric trace sample at row {i+1}') from exc
            if not all(math.isfinite(v) for v in values.values()):
                raise ValueError(f'nonfinite trace sample at row {i+1}')
            if not math.isclose(values['time_s'], (i+1)*.002, rel_tol=0, abs_tol=1e-8):
                raise ValueError(f'trace clock mismatch at row {i+1}')
            if any(row[k] not in ('True','False') for k in ('missing','feedback_hold')):
                raise ValueError(f'invalid trace flag at row {i+1}')
            if not re.fullmatch(r'(?:0|[1-9][0-9]*)', row['contacts']):
                raise ValueError(f'invalid contact count at row {i+1}')
            if row['phase'] not in ('pull', 'release') and values['analytical_tension_N'] != 0:
                raise ValueError(f'analytical tension outside registered phases at row {i+1}')
            absent = row['missing'] == 'True'
            if tick in forced and not absent:
                raise ValueError(f'forced dropout missing from trace at row {i+1}')
            if sub and absent != missing[-1]:
                raise ValueError(f'dropout changes within tick at row {i+1}')
            command = tuple(values[f'command_v{a}_m_s'] for a in 'xyz')
            if sub and command != previous_command:
                raise ValueError(f'command changes within tick at row {i+1}')
            previous_command = command
            held = row['feedback_hold'] == 'True'
            if validate_hold and not sub and i and force[-1] >= .10 and command[2] > 0:
                raise ValueError(f'positive advance despite preceding tick force at row {i+1}')
            if validate_hold and held and command[2] <= 0:
                raise ValueError(f'feedback hold without positive z command at row {i+1}')
            if validate_hold and held and not sub:
                raise ValueError(f'feedback hold at first substep at row {i+1}')
            if validate_hold and sub and hold[-1] and not held:
                raise ValueError(f'feedback hold clears within tick at row {i+1}')
            if validate_hold and sub and command[2] > 0 and not hold[-1]:
                if held != (force[-1] >= .10):
                    raise ValueError(f'feedback hold inconsistent with preceding force at row {i+1}')
            if absent and any(values[f'command_v{a}_m_s'] != 0 for a in 'xyz'):
                raise ValueError(f'nonzero dropout command at row {i+1}')
            if math.hypot(*(values[f'command_v{a}_m_s'] for a in 'xyz')) > .04+1e-12:
                raise ValueError(f'command speed exceeds protocol at row {i+1}')
            f,t,c,e,s = (values[k] for k in ('native_force_N','analytical_tension_N','clearance_m','tracking_error_m','actual_speed_m_s'))
            if min(f,t,e,s,values['mount_displacement_m']) < 0 or (f > 0 and row['contacts'] == '0'):
                raise ValueError(f'invalid measured reaction or norm at row {i+1}')
            if not math.isclose(c, min(values['actual_x_m'], values['actual_y_m'])-.005, rel_tol=0, abs_tol=1e-10):
                raise ValueError(f'clearance inconsistent with actual position at row {i+1}')
            position = tuple(values[f'actual_{a}_m'] for a in 'xyz')
            if not math.isclose(s, math.dist(position, previous_position)/.002,
                                      rel_tol=1e-8, abs_tol=1e-9):
                raise ValueError(f'actual speed inconsistent with position samples at row {i+1}')
            previous_position = position
            missing.append(absent); hold.append(held)
            force.append(f); tension.append(t); clearance.append(c); error.append(e); speed.append(s)
            contact_phase += int(row['phase']=='contact' and f>0)
        if reader.line_num != len(force) + 1:
            raise ValueError('unexpected trailing trace line')
    if len(force) != 3500:
        raise ValueError('incomplete native trace')
    # Scale before squaring to avoid overflow from finite trace samples.
    scale = max(error)
    rmse = scale * math.sqrt(math.fsum((x/scale)**2 for x in error)/len(error)) if scale else 0.0
    metrics = dict(physics_samples=len(force), peak_native_force_N=max(force),
        native_force_exceedances=sum(x>.10+1e-9 for x in force),
        positive_contact_samples=sum(x>0 for x in force), contact_observed=any(x>0 for x in force),
        contact_phase_positive_samples=contact_phase, contact_phase_observed=contact_phase>0,
        actual_boundary_violations=sum(x < -1e-9 for x in clearance),
        peak_analytical_tension_N=max(tension), tip_rmse_m=rmse,
        peak_actual_speed_m_s=max(speed), dropout_physics_samples=sum(missing), feedback_hold_samples=sum(hold))
    return metrics, missing


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate summary key: {key}')
        result[key] = value
    return result


def _reject_constant(token):
    raise ValueError(f'nonfinite summary number: {token}')


def _finite_float(token):
    value = float(token)
    if not math.isfinite(value):
        raise ValueError(f'nonfinite summary number: {token}')
    return value


def audit_case(root, *, source_sha, scenario, seed=3700):
    root = Path(root)
    if not isinstance(source_sha, str) or not re.fullmatch(r'[0-9a-f]{40}', source_sha) or not isinstance(scenario, str) or scenario not in SCENARIOS or type(seed) is not int:
        raise ValueError('invalid audit protocol')
    try:
        summary_text = (root/'summary.json').read_text(encoding='utf-8')
    except (OSError, UnicodeError) as exc:
        raise ValueError(f'{exc} [evidence: summary]') from exc
    try:
        report = json.loads(summary_text,
                            object_pairs_hook=_unique_object, parse_constant=_reject_constant,
                            parse_float=_finite_float)
    except (ValueError, RecursionError) as exc:
        raise ValueError(f'{exc} [evidence: summary]') from exc
    if not isinstance(report, dict):
        raise ValueError('native summary must be an object')
    for key in ('telemetry_sha256', 'metrics'):
        if not isinstance(report.get(key), dict):
            raise ValueError(f'native summary {key} must be an object')
    for mode in MODES:
        if not isinstance(report['metrics'].get(mode), dict):
            raise ValueError(f'native summary metrics/{mode} must be an object')
    for key in ('seed', 'source_sha', 'scenario', 'model_sha256'):
        if key not in report:
            raise ValueError(f'missing native summary field: {key}')
    for mode in MODES:
        if mode not in report['telemetry_sha256']:
            raise ValueError(f'missing native telemetry hash: {mode}')
    if (type(report['seed']) is not int
            or (report['source_sha'],report['scenario'],report['seed']) != (source_sha,scenario,seed)):
        raise ValueError('revision or protocol mismatch')
    for label, claimed_hash in [('model', report['model_sha256'])] + [
            (mode, report['telemetry_sha256'][mode]) for mode in MODES]:
        if not isinstance(claimed_hash, str) or not re.fullmatch(r'[0-9a-f]{64}', claimed_hash):
            raise ValueError(f'invalid native evidence hash: {label}')
    try:
        model_hash = digest(root/'contact.xml')
    except OSError as exc:
        raise ValueError(f'{exc} [evidence: model]') from exc
    if report['model_sha256'] != model_hash:
        raise ValueError('model hash mismatch [evidence: model]')
    metrics = {}; masks = []
    for mode in MODES:
        path = root/f'{mode}.csv'
        try:
            actual_hash = digest(path)
        except OSError as exc:
            raise ValueError(f'{exc} [trace: {mode}]') from exc
        if report['telemetry_sha256'][mode] != actual_hash:
            raise ValueError(f'telemetry hash mismatch: {mode} [trace: {mode}]')
        try:
            measured, mask = audit_trace(path,scenario,validate_hold=(mode == 'combined'))
        except (ValueError, csv.Error, OSError, OverflowError) as exc:
            raise ValueError(f'{exc} [trace: {mode}]') from exc
        if mode == 'raw' and measured['feedback_hold_samples'] != 0:
            raise ValueError('feedback hold in raw mode [trace: raw]')
        masks.append(mask)
        for key,value in measured.items():
            if key not in report['metrics'][mode]:
                raise ValueError(f'missing native summary metric: {mode}/{key}')
            claimed = report['metrics'][mode][key]
            if type(value) is float:
                try:
                    ok = type(claimed) in (float,int) and claimed >= 0 and math.isclose(value,claimed,rel_tol=1e-12,abs_tol=1e-12)
                except OverflowError:
                    ok = False
            else:
                ok = type(claimed) is type(value) and claimed == value
            if not ok:
                raise ValueError(f'summary metric mismatch: {mode}/{key}')
        metrics[mode] = measured
    if masks[0] != masks[1]:
        first = next(i for i, (raw, combined) in enumerate(zip(*masks), 1) if raw != combined)
        raise ValueError(f'unmatched observation dropout masks at row {first}')
    return dict(status='audited', contact_qualified=all(m['contact_phase_observed'] for m in metrics.values()),
                metrics=metrics, clinical_validation='not_assessed')


def run_sweep(output, *, source_sha, seed=3700, audit_only=False):
    output = Path(output)
    if not isinstance(source_sha, str) or not re.fullmatch(r'[0-9a-f]{40}',source_sha) or type(seed) is not int or type(audit_only) is not bool:
        raise ValueError('invalid sweep protocol')
    if not audit_only:
        output.mkdir(parents=True,exist_ok=False)
    cases = {}
    for scenario in SCENARIOS:
        try:
            if not audit_only:
                try:
                    from .native_staged import main as run_native
                    code = run_native([str(output/scenario),'--source-sha',source_sha,'--scenario',scenario,'--seed',str(seed)])
                except SystemExit as exc:
                    raise RuntimeError(f'native producer raised SystemExit: {exc.code}') from exc
                if type(code) is not int or code != 0:
                    raise RuntimeError(f'native exit {code}')
            cases[scenario] = audit_case(output/scenario,source_sha=source_sha,scenario=scenario,seed=seed)
        except (OSError, ValueError, KeyError, TypeError, RuntimeError, ImportError, OverflowError, RecursionError, csv.Error) as exc:
            cases[scenario] = dict(status='incomplete', reason=str(exc), contact_qualified=False)
    result = dict(source_sha=source_sha,seed=seed,cases=cases,
                  all_traces_audited=all(c['status']=='audited' for c in cases.values()),
                  all_contact_qualified=all(c['contact_qualified'] for c in cases.values()),
                  clinical_validation='not_assessed')
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path); p.add_argument('--source-sha',required=True)
    p.add_argument('--seed',type=int,default=3700); p.add_argument('--audit-only',action='store_true')
    a = p.parse_args(argv)
    report = run_sweep(a.output,source_sha=a.source_sha,seed=a.seed,audit_only=a.audit_only)
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False))
    return 0 if report['all_traces_audited'] and report['all_contact_qualified'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
