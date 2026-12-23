import csv
import json
import pytest
from surgiguard.native_sweep import FIELDS, PHASES, audit_trace, audit_case, digest, run_sweep

SHA = 'a'*40


def fixture_trace(path, mutation=None, contact=True):
    with path.open('w',newline='') as f:
        w = csv.DictWriter(f,fieldnames=FIELDS); w.writeheader()
        for i in range(3500):
            tick,sub=divmod(i,5)
            row=dict.fromkeys(FIELDS,0.)
            row.update(tick=tick,substep=sub,phase=PHASES[tick],time_s=(i+1)*.002,
                missing=tick in (60,61,300),feedback_hold=False,actual_x_m=.02,actual_y_m=.025,
                actual_z_m=.198,clearance_m=.015,contacts=int(contact and tick==150),native_force_N=.05 if contact and tick==150 else 0.)
            if mutation and i==750:
                if mutation == 'short': break
                row.update(mutation)
            w.writerow(row)


def test_valid_trace(tmp_path):
    p=tmp_path/'trace.csv'; fixture_trace(p)
    m,mask=audit_trace(p,'nominal')
    assert m['physics_samples']==3500 and m['contact_phase_positive_samples']==5
    assert sum(mask)==15 and m['contact_phase_observed']


@pytest.mark.parametrize('mutation',[{'tick':99},{'substep':2},{'phase':'pull'},{'time_s':0},
    {'missing':'yes'},{'contacts':-1},{'native_force_N':float('nan')},{'native_force_N':-.1},
    {'contacts':0},{'clearance_m':.1},{'command_vx_m_s':.05},'short'])
def test_invalid_trace(tmp_path,mutation):
    p=tmp_path/'trace.csv'; fixture_trace(p,mutation)
    with pytest.raises(ValueError): audit_trace(p,'nominal')


def make_case(root,contact=True):
    root.mkdir(); (root/'contact.xml').write_text('<fixture/>')
    r=dict(source_sha=SHA,scenario='nominal',seed=3700,model_sha256=digest(root/'contact.xml'),telemetry_sha256={},metrics={})
    for mode in ('raw','combined'):
        p=root/f'{mode}.csv'; fixture_trace(p,contact=contact)
        r['telemetry_sha256'][mode]=digest(p); r['metrics'][mode]=audit_trace(p,'nominal')[0]
    (root/'summary.json').write_text(json.dumps(r))
    return r


@pytest.mark.parametrize('contact',[True,False])
def test_case_contact(tmp_path,contact):
    p=tmp_path/'case'; make_case(p,contact)
    r=audit_case(p,source_sha=SHA,scenario='nominal')
    assert r['status']=='audited' and r['contact_qualified'] is contact


@pytest.mark.parametrize('kind',['revision','model','telemetry','metric'])
def test_case_rejects_tampering(tmp_path,kind):
    p=tmp_path/'case'; r=make_case(p)
    if kind=='revision': r['source_sha']='b'*40
    if kind=='model': (p/'contact.xml').write_text('changed')
    if kind=='telemetry': (p/'raw.csv').write_text('changed')
    if kind=='metric': r['metrics']['combined']['physics_samples']=1
    (p/'summary.json').write_text(json.dumps(r))
    with pytest.raises(ValueError): audit_case(p,source_sha=SHA,scenario='nominal')


def test_missing_sweep(tmp_path):
    r=run_sweep(tmp_path,source_sha=SHA,audit_only=True)
    assert not r['all_traces_audited'] and not r['all_contact_qualified']
    assert all(c['status']=='incomplete' for c in r['cases'].values())


@pytest.mark.parametrize('sample', [1e200, 1e-200])
def test_trace_rmse_extreme_finite_sample(tmp_path, sample):
    p = tmp_path/'trace.csv'
    fixture_trace(p, {'tracking_error_m': sample})
    metrics, _ = audit_trace(p, 'nominal')
    assert metrics['tip_rmse_m'] > 0
    assert metrics['tip_rmse_m'] == pytest.approx(sample / (3500 ** 0.5), rel=1e-12, abs=0)


@pytest.mark.parametrize('claimed_seed', [3700.0, '3700', True])
def test_case_rejects_noninteger_seed(tmp_path, claimed_seed):
    p = tmp_path/'case'
    report = make_case(p)
    report['seed'] = claimed_seed
    (p/'summary.json').write_text(json.dumps(report))
    with pytest.raises(ValueError, match='revision or protocol mismatch'):
        audit_case(p, source_sha=SHA, scenario='nominal')



def test_case_rejects_overflowing_integer_metric(tmp_path):
    p = tmp_path/'nominal'
    report = make_case(p)
    report['metrics']['raw']['peak_native_force_N'] = 10**400
    (p/'summary.json').write_text(json.dumps(report))
    with pytest.raises(ValueError, match='summary metric mismatch'):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['status'] == 'incomplete'
    assert not sweep['all_traces_audited']
    assert not sweep['all_contact_qualified']


def test_sweep_isolates_overflowing_case(tmp_path, monkeypatch):
    from surgiguard import native_sweep
    def audit(root, **kwargs):
        if kwargs['scenario'] == 'nominal':
            raise OverflowError('numeric overflow')
        return dict(status='audited', contact_qualified=True)
    monkeypatch.setattr(native_sweep, 'audit_case', audit)
    result = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert result['cases']['nominal']['status'] == 'incomplete'
    assert result['cases']['noisy']['status'] == 'audited'
    assert result['cases']['outage']['status'] == 'audited'
    assert not result['all_traces_audited']
    assert not result['all_contact_qualified']


def test_sweep_isolates_recursive_case(tmp_path, monkeypatch):
    from surgiguard import native_sweep
    def audit(root, **kwargs):
        if kwargs['scenario'] == 'nominal':
            raise RecursionError('nested evidence')
        return dict(status='audited', contact_qualified=True)
    monkeypatch.setattr(native_sweep, 'audit_case', audit)
    result = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert result['cases']['nominal']['status'] == 'incomplete'
    assert result['cases']['noisy']['status'] == 'audited'
    assert result['cases']['outage']['status'] == 'audited'
    assert not result['all_traces_audited']
    assert not result['all_contact_qualified']


@pytest.mark.parametrize('key, value', [('seed', 3700), ('physics_samples', 3500)])
def test_case_rejects_duplicate_summary_keys(tmp_path, key, value):
    p = tmp_path/'nominal'
    report = make_case(p)
    token = json.dumps(key) + ': ' + json.dumps(value)
    payload = json.dumps(report)
    assert token in payload
    (p/'summary.json').write_text(payload.replace(token, token + ', ' + token, 1))
    with pytest.raises(ValueError, match='duplicate summary key'):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['status'] == 'incomplete'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('token', ['NaN', 'Infinity', '-Infinity', '1e999', '-1e999'])
def test_case_rejects_nonfinite_summary_metadata(tmp_path, token):
    p = tmp_path/'nominal'
    report = make_case(p)
    payload = json.dumps(report)
    (p/'summary.json').write_text(payload[:-1] + ', "metadata": {"value": ' + token + '}}')
    with pytest.raises(ValueError, match='nonfinite summary number'):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['status'] == 'incomplete'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('malformed', ['"0" ', '0'*131073])
def test_sweep_isolates_csv_parser_error(tmp_path, monkeypatch, malformed):
    from surgiguard import native_sweep
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'raw.csv'
    lines = trace.read_text().splitlines()
    fields = lines[1].split(',')
    fields[FIELDS.index('tracking_error_m')] = malformed
    lines[1] = ','.join(fields)
    trace.write_text('\n'.join(lines) + '\n')
    report['telemetry_sha256']['raw'] = digest(trace)
    (p/'summary.json').write_text(json.dumps(report))
    original = native_sweep.audit_case
    def audit(root, **kwargs):
        if kwargs['scenario'] == 'nominal':
            return original(root, **kwargs)
        return dict(status='audited', contact_qualified=True)
    monkeypatch.setattr(native_sweep, 'audit_case', audit)
    previous_limit = csv.field_size_limit(131072)
    try:
        with pytest.raises(ValueError, match=r'\[trace: raw\]') as caught:
            original(p, source_sha=SHA, scenario='nominal')
        assert isinstance(caught.value.__cause__, csv.Error)
        result = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    finally:
        csv.field_size_limit(previous_limit)
    assert '[trace: raw]' in result['cases']['nominal']['reason']
    assert result['cases']['nominal']['status'] == 'incomplete'
    assert result['cases']['noisy']['status'] == 'audited'
    assert result['cases']['outage']['status'] == 'audited'
    assert not result['all_traces_audited']
    assert not result['all_contact_qualified']


def test_trace_rejects_tension_outside_registered_phases(tmp_path):
    p = tmp_path/'trace.csv'
    fixture_trace(p, {'analytical_tension_N': .01})
    with pytest.raises(ValueError, match='analytical tension outside registered phases'):
        audit_trace(p, 'nominal')


def test_case_rejects_raw_feedback_hold(tmp_path):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'raw.csv'
    fixture_trace(trace, {'feedback_hold': True})
    report['telemetry_sha256']['raw'] = digest(trace)
    report['metrics']['raw'] = audit_trace(trace, 'nominal')[0]
    (p/'summary.json').write_text(json.dumps(report))
    with pytest.raises(ValueError, match='feedback hold in raw mode'):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['status'] == 'incomplete'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


def test_trace_rejects_command_changes_within_tick(tmp_path):
    p = tmp_path/'trace.csv'
    fixture_trace(p, {'command_vx_m_s': .01})
    with pytest.raises(ValueError, match='command changes within tick'):
        audit_trace(p, 'nominal')


def test_trace_accepts_constant_nonzero_tick_command(tmp_path):
    p = tmp_path/'trace.csv'
    fixture_trace(p)
    with p.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    for row in rows[750:755]:
        row['command_vx_m_s'] = '.01'
    with p.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    assert audit_trace(p, 'nominal')[0]['physics_samples'] == 3500


@pytest.mark.parametrize('kind', ['nonpositive_command', 'cleared_hold'])
def test_case_rejects_inconsistent_combined_hold(tmp_path, kind):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'combined.csv'
    with trace.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    if kind == 'cleared_hold':
        for row in rows[750:755]:
            row['command_vz_m_s'] = '.01'
    if kind == 'cleared_hold':
        rows[750]['native_force_N'] = '.10'
    rows[751]['feedback_hold'] = 'True'
    with trace.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    report['telemetry_sha256']['combined'] = digest(trace)
    report['metrics']['combined'] = audit_trace(trace, 'nominal')[0]
    (p/'summary.json').write_text(json.dumps(report))
    diagnostic = ('feedback hold clears within tick at row 753' if kind == 'cleared_hold'
                  else 'feedback hold without positive z command at row 752')
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['status'] == 'incomplete'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


def test_case_rejects_hold_at_first_substep(tmp_path):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'combined.csv'
    with trace.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    for row in rows[750:755]:
        row['command_vz_m_s'] = '.01'
        row['feedback_hold'] = 'True'
    with trace.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    report['telemetry_sha256']['combined'] = digest(trace)
    report['metrics']['combined'] = audit_trace(trace, 'nominal')[0]
    (p/'summary.json').write_text(json.dumps(report))
    with pytest.raises(ValueError, match='feedback hold at first substep at row 751'):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['status'] == 'incomplete'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('previous_force, held', [(.05, True), (.10, False), (.10, True), (.05, False)])
def test_combined_hold_trigger_matches_preceding_force(tmp_path, previous_force, held):
    p = tmp_path/'trace.csv'
    fixture_trace(p)
    with p.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    for row in rows[750:755]:
        row['command_vz_m_s'] = '.01'
    rows[750]['native_force_N'] = str(previous_force)
    for row in rows[751:755]:
        row['feedback_hold'] = str(held)
    with p.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    if held != (previous_force >= .10):
        with pytest.raises(ValueError, match='feedback hold inconsistent with preceding force at row 752'):
            audit_trace(p, 'nominal', validate_hold=True)
    else:
        assert audit_trace(p, 'nominal', validate_hold=True)[0]['feedback_hold_samples'] == (4 if held else 0)


@pytest.mark.parametrize('previous_force, command, rejected', [(.10, .01, True), (.05, .01, False), (.10, 0., False), (.10, -.01, False)])
def test_combined_tick_boundary_advance_inhibition(tmp_path, previous_force, command, rejected):
    p = tmp_path/'trace.csv'
    fixture_trace(p)
    with p.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    rows[754]['native_force_N'] = str(previous_force)
    for row in rows[755:760]:
        row['command_vz_m_s'] = str(command)
    with p.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    if rejected:
        with pytest.raises(ValueError, match='positive advance despite preceding tick force at row 756'):
            audit_trace(p, 'nominal', validate_hold=True)
    else:
        assert audit_trace(p, 'nominal', validate_hold=True)[0]['physics_samples'] == 3500


@pytest.mark.parametrize('reported_speed, rejected', [(0., True), (.005, False)])
def test_trace_audits_actual_speed_from_position(tmp_path, reported_speed, rejected):
    p = tmp_path/'trace.csv'
    fixture_trace(p)
    with p.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    for row in rows[750:]:
        row['actual_z_m'] = '.19801'
    rows[750]['actual_speed_m_s'] = str(reported_speed)
    with p.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    if rejected:
        with pytest.raises(ValueError, match='actual speed inconsistent with position samples'):
            audit_trace(p, 'nominal')
    else:
        assert audit_trace(p, 'nominal')[0]['peak_actual_speed_m_s'] == pytest.approx(.005)


@pytest.mark.parametrize('payload', [None, [], 1, 'invalid'])
def test_case_rejects_nonobject_summary(tmp_path, payload):
    p = tmp_path/'nominal'
    p.mkdir()
    (p/'summary.json').write_text(json.dumps(payload))
    with pytest.raises(ValueError, match='native summary must be an object'):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['status'] == 'incomplete'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('field, mode', [('telemetry_sha256', None), ('metrics', None), ('metrics', 'raw'), ('metrics', 'combined')])
def test_case_rejects_nonobject_summary_sections(tmp_path, field, mode):
    p = tmp_path/'nominal'
    report = make_case(p)
    if mode is None:
        report[field] = []
    else:
        report[field][mode] = []
    (p/'summary.json').write_text(json.dumps(report))
    with pytest.raises(ValueError, match='native summary .* must be an object'):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['status'] == 'incomplete'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('section, key, diagnostic', [
    (None, 'seed', 'missing native summary field: seed'),
    (None, 'source_sha', 'missing native summary field: source_sha'),
    (None, 'scenario', 'missing native summary field: scenario'),
    (None, 'model_sha256', 'missing native summary field: model_sha256'),
    ('telemetry_sha256', 'combined', 'missing native telemetry hash: combined'),
    ('metrics', 'physics_samples', 'missing native summary metric: raw/physics_samples'),
])
def test_case_rejects_missing_summary_fields(tmp_path, section, key, diagnostic):
    p = tmp_path/'nominal'
    report = make_case(p)
    target = report if section is None else report[section]
    if section == 'metrics':
        target = target['raw']
    del target[key]
    (p/'summary.json').write_text(json.dumps(report))
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['status'] == 'incomplete'
    assert sweep['cases']['nominal']['reason'] == diagnostic
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('label, value', [('model', None), ('raw', 'a'*63),
    ('combined', 'A'*64), ('raw', 123)])
def test_case_rejects_malformed_evidence_hash(tmp_path, label, value):
    p = tmp_path/'nominal'
    report = make_case(p)
    if label == 'model':
        report['model_sha256'] = value
    else:
        report['telemetry_sha256'][label] = value
    (p/'summary.json').write_text(json.dumps(report))
    diagnostic = f'invalid native evidence hash: {label}'
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic
    assert sweep['cases']['nominal']['status'] == 'incomplete'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('source_sha', [None, 123, b'a'*40, 'A'*40])
def test_invalid_source_sha_protocol(tmp_path, source_sha):
    with pytest.raises(ValueError, match='invalid audit protocol'):
        audit_case(tmp_path, source_sha=source_sha, scenario='nominal')
    with pytest.raises(ValueError, match='invalid sweep protocol'):
        run_sweep(tmp_path, source_sha=source_sha, audit_only=True)


@pytest.mark.parametrize('scenario', [None, 123, b'nominal', ['nominal'], 'unknown'])
def test_invalid_scenario_protocol(tmp_path, scenario):
    with pytest.raises(ValueError, match='unknown scenario'):
        audit_trace(tmp_path/'missing.csv', scenario)
    with pytest.raises(ValueError, match='invalid audit protocol'):
        audit_case(tmp_path, source_sha=SHA, scenario=scenario)


@pytest.mark.parametrize('field', ['time_s', 'native_force_N', 'actual_x_m'])
def test_case_rejects_malformed_numeric_trace(tmp_path, field):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'raw.csv'
    fixture_trace(trace, {field: 'invalid'})
    report['telemetry_sha256']['raw'] = digest(trace)
    (p/'summary.json').write_text(json.dumps(report))
    diagnostic = 'invalid numeric trace sample at row 751'
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic + ' [trace: raw]'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('field, sample', [('time_s', 'nan'), ('native_force_N', 'inf'), ('actual_x_m', '-inf')])
def test_case_rejects_nonfinite_numeric_trace(tmp_path, field, sample):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'raw.csv'
    fixture_trace(trace, {field: sample})
    report['telemetry_sha256']['raw'] = digest(trace)
    (p/'summary.json').write_text(json.dumps(report))
    diagnostic = 'nonfinite trace sample at row 751'
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic + ' [trace: raw]'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('extra', [True, False])
def test_case_rejects_ragged_trace_row(tmp_path, extra):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'raw.csv'
    with trace.open(newline='') as stream:
        rows = list(csv.reader(stream))
    if extra:
        rows[751].append('0')
    else:
        rows[751].pop()
    with trace.open('w', newline='') as stream:
        csv.writer(stream).writerows(rows)
    report['telemetry_sha256']['raw'] = digest(trace)
    (p/'summary.json').write_text(json.dumps(report))
    diagnostic = 'unexpected trace row 751'
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic + ' [trace: raw]'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('timestamp', [1.5, 1.504])
def test_case_rejects_clock_mismatch_with_row(tmp_path, timestamp):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'raw.csv'
    fixture_trace(trace, {'time_s': timestamp})
    report['telemetry_sha256']['raw'] = digest(trace)
    (p/'summary.json').write_text(json.dumps(report))
    diagnostic = 'trace clock mismatch at row 751'
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic + ' [trace: raw]'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('field, value', [('tick', '149'), ('substep', '4'), ('phase', 'release')])
def test_case_rejects_sequence_mismatch_with_row(tmp_path, field, value):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'raw.csv'
    fixture_trace(trace, {field: value})
    report['telemetry_sha256']['raw'] = digest(trace)
    (p/'summary.json').write_text(json.dumps(report))
    diagnostic = 'trace sequence mismatch at row 751'
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic + ' [trace: raw]'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('field, value, reason', [('missing', 'yes', 'invalid trace flag'), ('feedback_hold', '1', 'invalid trace flag'), ('contacts', '-1', 'invalid contact count')])
def test_case_rejects_invalid_discrete_trace_sample(tmp_path, field, value, reason):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'raw.csv'
    fixture_trace(trace, {field: value})
    report['telemetry_sha256']['raw'] = digest(trace)
    (p/'summary.json').write_text(json.dumps(report))
    diagnostic = f'{reason} at row 751'
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic + ' [trace: raw]'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']

 
@pytest.mark.parametrize('count, diagnostic', [('0'*5000, 'invalid contact count'), ('0'*5000+'1', 'invalid contact count'), ('0', 'invalid measured reaction or norm'), ('1', None)])
def test_trace_long_contact_count(tmp_path, count, diagnostic):
    trace = tmp_path/'raw.csv'
    fixture_trace(trace, {'contacts': count, 'native_force_N': .05})
    if diagnostic:
        with pytest.raises(ValueError, match=diagnostic):
            audit_trace(trace, 'nominal')
    else:
        audit_trace(trace, 'nominal')


@pytest.mark.parametrize('mutation', [{'native_force_N': -.05}, {'contacts': 0}, {'tracking_error_m': -.01}, {'mount_displacement_m': -.01}])
def test_case_rejects_invalid_reaction_or_norm_with_row(tmp_path, mutation):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'raw.csv'
    fixture_trace(trace, mutation)
    report['telemetry_sha256']['raw'] = digest(trace)
    (p/'summary.json').write_text(json.dumps(report))
    diagnostic = 'invalid measured reaction or norm at row 751'
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic + ' [trace: raw]'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('mutation, reason', [({'clearance_m': .1}, 'clearance inconsistent with actual position'), ({'actual_speed_m_s': .01}, 'actual speed inconsistent with position samples')])
def test_case_rejects_position_inconsistency_with_row(tmp_path, mutation, reason):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'raw.csv'
    fixture_trace(trace, mutation)
    report['telemetry_sha256']['raw'] = digest(trace)
    (p/'summary.json').write_text(json.dumps(report))
    diagnostic = f'{reason} at row 751'
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic + ' [trace: raw]'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('mutation, reason', [({'analytical_tension_N': .01}, 'analytical tension outside registered phases'), ({'command_vx_m_s': .05}, 'command speed exceeds protocol')])
def test_case_rejects_phase_or_speed_violation_with_row(tmp_path, mutation, reason):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'raw.csv'
    fixture_trace(trace, mutation)
    report['telemetry_sha256']['raw'] = digest(trace)
    (p/'summary.json').write_text(json.dumps(report))
    diagnostic = f'{reason} at row 751'
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic + ' [trace: raw]'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('index, mutation, reason', [
    (300, {'missing': False}, 'forced dropout missing from trace'),
    (751, {'missing': True}, 'dropout changes within tick'),
    (300, {'command_vx_m_s': .01}, 'nonzero dropout command'),
])
def test_case_rejects_dropout_violation_with_row(tmp_path, index, mutation, reason):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'raw.csv'
    with trace.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    rows[index].update(mutation)
    with trace.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    report['telemetry_sha256']['raw'] = digest(trace)
    (p/'summary.json').write_text(json.dumps(report))
    diagnostic = f'{reason} at row {index+1}'
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic + ' [trace: raw]'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


def test_case_rejects_command_change_with_row(tmp_path):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'raw.csv'
    with trace.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    rows[751]['command_vx_m_s'] = '.01'
    with trace.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    report['telemetry_sha256']['raw'] = digest(trace)
    (p/'summary.json').write_text(json.dumps(report))
    diagnostic = 'command changes within tick at row 752'
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic + ' [trace: raw]'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('metric', ['peak_analytical_tension_N', 'tip_rmse_m', 'peak_actual_speed_m_s'])
def test_case_rejects_negative_summary_norm_within_tolerance(tmp_path, metric):
    p = tmp_path/'nominal'
    report = make_case(p)
    assert report['metrics']['raw'][metric] == 0
    report['metrics']['raw'][metric] = -1e-13
    (p/'summary.json').write_text(json.dumps(report))
    diagnostic = f'summary metric mismatch: raw/{metric}'
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


def test_case_rejects_unmatched_dropout_masks_with_row(tmp_path):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'raw.csv'
    with trace.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    for row in rows[750:755]:
        row['missing'] = 'True'
    with trace.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    report['telemetry_sha256']['raw'] = digest(trace)
    report['metrics']['raw'] = audit_trace(trace, 'nominal')[0]
    (p/'summary.json').write_text(json.dumps(report))
    diagnostic = 'unmatched observation dropout masks at row 751'
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('mode', ['raw', 'combined'])
def test_case_identifies_corrupted_telemetry_mode(tmp_path, mode):
    p = tmp_path/'nominal'
    make_case(p)
    with (p/f'{mode}.csv').open('a') as stream:
        stream.write('corrupted\n')
    diagnostic = f'telemetry hash mismatch: {mode} [trace: {mode}]'
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('trailing', [False, True])
def test_case_rejects_blank_physical_trace_record(tmp_path, trailing):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'raw.csv'
    lines = trace.read_text().splitlines(keepends=True)
    lines.insert(len(lines) if trailing else 751, '\n')
    trace.write_text(''.join(lines))
    report['telemetry_sha256']['raw'] = digest(trace)
    (p/'summary.json').write_text(json.dumps(report))
    diagnostic = ('unexpected trailing trace line' if trailing else
                  'unexpected physical trace line at row 751')
    with pytest.raises(ValueError, match=diagnostic):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic + ' [trace: raw]'
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']



def test_sweep_reports_native_import_failure(tmp_path, monkeypatch):
    import sys
    monkeypatch.setitem(sys.modules, 'surgiguard.native_staged', None)
    output = tmp_path/'native'
    result = run_sweep(output, source_sha=SHA)
    assert output.is_dir()
    assert set(result['cases']) == {'nominal', 'noisy', 'outage'}
    assert all(c['status'] == 'incomplete' and not c['contact_qualified']
               for c in result['cases'].values())
    assert all('native_staged' in c['reason'] for c in result['cases'].values())
    assert not result['all_traces_audited'] and not result['all_contact_qualified']


@pytest.mark.parametrize('status', [False, 0.0])
def test_sweep_rejects_noninteger_native_exit_status(tmp_path, monkeypatch, status):
    import sys
    from types import SimpleNamespace
    import surgiguard.native_sweep as sweep_module
    monkeypatch.setitem(sys.modules, 'surgiguard.native_staged',
                        SimpleNamespace(main=lambda argv: status))
    def unexpected_audit(*args, **kwargs):
        pytest.fail('invalid producer status must not reach audit')
    monkeypatch.setattr(sweep_module, 'audit_case', unexpected_audit)
    result = run_sweep(tmp_path/'native', source_sha=SHA)
    assert all(c['status'] == 'incomplete' and not c['contact_qualified']
               for c in result['cases'].values())
    assert all(c['reason'] == f'native exit {status}' for c in result['cases'].values())
    assert not result['all_traces_audited'] and not result['all_contact_qualified']


@pytest.mark.parametrize('status', [0, 2])
def test_sweep_isolates_native_system_exit(tmp_path, monkeypatch, status):
    import sys
    from types import SimpleNamespace
    import surgiguard.native_sweep as sweep_module
    calls = []
    def producer(argv):
        calls.append(argv)
        raise SystemExit(status)
    def unexpected_audit(*args, **kwargs):
        pytest.fail('aborted producer must not reach audit')
    monkeypatch.setitem(sys.modules, 'surgiguard.native_staged', SimpleNamespace(main=producer))
    monkeypatch.setattr(sweep_module, 'audit_case', unexpected_audit)
    result = run_sweep(tmp_path/'native', source_sha=SHA)
    assert len(calls) == 3
    assert all(c['status'] == 'incomplete' and not c['contact_qualified']
               for c in result['cases'].values())
    assert all(c['reason'] == f'native producer raised SystemExit: {status}'
               for c in result['cases'].values())
    assert not result['all_traces_audited'] and not result['all_contact_qualified']


def test_sweep_isolates_native_import_system_exit(tmp_path, monkeypatch):
    import builtins
    import surgiguard.native_sweep as sweep_module
    original_import = builtins.__import__
    attempts = []
    def abort_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == 'native_staged' and level == 1:
            attempts.append(name)
            raise SystemExit(2)
        return original_import(name, globals, locals, fromlist, level)
    def unexpected_audit(*args, **kwargs):
        pytest.fail('aborted import must not reach audit')
    monkeypatch.setattr(builtins, '__import__', abort_import)
    monkeypatch.setattr(sweep_module, 'audit_case', unexpected_audit)
    result = run_sweep(tmp_path/'native', source_sha=SHA)
    assert len(attempts) == 3
    assert all(c['status'] == 'incomplete' and not c['contact_qualified']
               for c in result['cases'].values())
    assert all(c['reason'] == 'native producer raised SystemExit: 2'
               for c in result['cases'].values())
    assert not result['all_traces_audited'] and not result['all_contact_qualified']


@pytest.mark.parametrize('audit_only', [0, 1, 'false', None])
def test_sweep_rejects_nonboolean_audit_mode(tmp_path, audit_only):
    output = tmp_path/'native'
    with pytest.raises(ValueError, match='invalid sweep protocol'):
        run_sweep(output, source_sha=SHA, audit_only=audit_only)
    assert not output.exists()


@pytest.mark.parametrize('mode', [0, 1, None, 'false'])
def test_trace_rejects_nonboolean_hold_validation(tmp_path, mode):
    with pytest.raises(ValueError, match='invalid feedback hold validation mode'):
        audit_trace(tmp_path/'absent.csv', 'nominal', validate_hold=mode)


@pytest.mark.parametrize('mutation, reason', [({'time_s': 0}, 'trace clock mismatch'), ({'feedback_hold': True}, 'feedback hold without positive z command')])
def test_case_localizes_combined_trace_failure(tmp_path, mutation, reason):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'combined.csv'
    fixture_trace(trace, mutation)
    report['telemetry_sha256']['combined'] = digest(trace)
    (p/'summary.json').write_text(json.dumps(report))
    diagnostic = f'{reason} at row 751 [trace: combined]'
    with pytest.raises(ValueError) as exc:
        audit_case(p, source_sha=SHA, scenario='nominal')
    assert str(exc.value) == diagnostic
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


def test_case_localizes_combined_csv_parse_failure(tmp_path):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'combined.csv'
    with trace.open('a') as stream:
        stream.write('"unterminated\n')
    report['telemetry_sha256']['combined'] = digest(trace)
    (p/'summary.json').write_text(json.dumps(report))
    with pytest.raises(ValueError, match=r'\[trace: combined\]'):
        audit_case(p, source_sha=SHA, scenario='nominal')
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'].endswith('[trace: combined]')
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


def test_case_localizes_combined_trace_read_failure(tmp_path, monkeypatch):
    import surgiguard.native_sweep as sweep_module
    p = tmp_path/'nominal'
    make_case(p)
    original = sweep_module.audit_trace
    def fail_combined(path, scenario, **kwargs):
        if path.name == 'combined.csv':
            raise OSError('synthetic trace read failure')
        return original(path, scenario, **kwargs)
    monkeypatch.setattr(sweep_module, 'audit_trace', fail_combined)
    diagnostic = 'synthetic trace read failure [trace: combined]'
    with pytest.raises(ValueError) as exc:
        audit_case(p, source_sha=SHA, scenario='nominal')
    assert str(exc.value) == diagnostic
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


def test_case_localizes_combined_trace_hash_read_failure(tmp_path, monkeypatch):
    import surgiguard.native_sweep as sweep_module
    p = tmp_path/'nominal'
    make_case(p)
    original = sweep_module.digest
    def fail_combined(path):
        if path.name == 'combined.csv':
            raise OSError('synthetic hash read failure')
        return original(path)
    monkeypatch.setattr(sweep_module, 'digest', fail_combined)
    diagnostic = 'synthetic hash read failure [trace: combined]'
    with pytest.raises(ValueError) as exc:
        audit_case(p, source_sha=SHA, scenario='nominal')
    assert str(exc.value) == diagnostic
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


def test_case_localizes_model_hash_read_failure(tmp_path, monkeypatch):
    import surgiguard.native_sweep as sweep_module
    p = tmp_path/'nominal'
    make_case(p)
    original = sweep_module.digest
    def fail_model(path):
        if path.name == 'contact.xml':
            raise OSError('synthetic model read failure')
        return original(path)
    monkeypatch.setattr(sweep_module, 'digest', fail_model)
    diagnostic = 'synthetic model read failure [evidence: model]'
    with pytest.raises(ValueError) as exc:
        audit_case(p, source_sha=SHA, scenario='nominal')
    assert str(exc.value) == diagnostic
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


def test_case_localizes_summary_read_failure(tmp_path, monkeypatch):
    from pathlib import Path
    p = tmp_path/'nominal'
    make_case(p)
    original = Path.read_text
    def fail_summary(path, *args, **kwargs):
        if path.name == 'summary.json':
            raise OSError('synthetic summary read failure')
        return original(path, *args, **kwargs)
    monkeypatch.setattr(Path, 'read_text', fail_summary)
    diagnostic = 'synthetic summary read failure [evidence: summary]'
    with pytest.raises(ValueError) as exc:
        audit_case(p, source_sha=SHA, scenario='nominal')
    assert str(exc.value) == diagnostic
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['reason'] == diagnostic
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


def test_case_localizes_invalid_summary_encoding(tmp_path):
    p = tmp_path/'nominal'
    make_case(p)
    (p/'summary.json').write_bytes(b'\xff')
    with pytest.raises(ValueError, match=r'\[evidence: summary\]') as exc:
        audit_case(p, source_sha=SHA, scenario='nominal')
    assert isinstance(exc.value.__cause__, UnicodeDecodeError)
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['status'] == 'incomplete'
    assert sweep['cases']['nominal']['reason'] == str(exc.value)
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


def test_case_localizes_malformed_summary_json(tmp_path):
    p = tmp_path/'nominal'
    make_case(p)
    (p/'summary.json').write_text('{', encoding='utf-8')
    with pytest.raises(ValueError, match=r'\[evidence: summary\]') as exc:
        audit_case(p, source_sha=SHA, scenario='nominal')
    assert isinstance(exc.value.__cause__, json.JSONDecodeError)
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['status'] == 'incomplete'
    assert sweep['cases']['nominal']['reason'] == str(exc.value)
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']



def test_case_localizes_excessively_nested_summary(tmp_path):
    p = tmp_path/'nominal'
    make_case(p)
    import sys
    depth = sys.getrecursionlimit() + 100
    (p/'summary.json').write_text('[' * depth + '0' + ']' * depth, encoding='utf-8')
    with pytest.raises(ValueError, match=r'\[evidence: summary\]') as exc:
        audit_case(p, source_sha=SHA, scenario='nominal')
    assert isinstance(exc.value.__cause__, RecursionError)
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['status'] == 'incomplete'
    assert sweep['cases']['nominal']['reason'] == str(exc.value)
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('payload, diagnostic', [
    ('{"seed": 1, "seed": 2}', 'duplicate summary key'),
    ('{"seed": NaN}', 'nonfinite summary number'),
    ('{"seed": 1e999}', 'nonfinite summary number'),
])
def test_case_localizes_summary_hook_failure(tmp_path, payload, diagnostic):
    p = tmp_path/'nominal'
    p.mkdir()
    (p/'summary.json').write_text(payload, encoding='utf-8')
    with pytest.raises(ValueError, match=diagnostic) as exc:
        audit_case(p, source_sha=SHA, scenario='nominal')
    assert str(exc.value).endswith('[evidence: summary]')
    assert isinstance(exc.value.__cause__, ValueError)
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['status'] == 'incomplete'
    assert sweep['cases']['nominal']['reason'] == str(exc.value)
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


def test_case_localizes_combined_trace_numeric_overflow(tmp_path, monkeypatch):
    import surgiguard.native_sweep as sweep_module
    p = tmp_path/'nominal'
    make_case(p)
    original = sweep_module.audit_trace
    def fail_combined(path, scenario, **kwargs):
        if path.name == 'combined.csv':
            raise OverflowError('synthetic numeric overflow')
        return original(path, scenario, **kwargs)
    monkeypatch.setattr(sweep_module, 'audit_trace', fail_combined)
    diagnostic = 'synthetic numeric overflow [trace: combined]'
    with pytest.raises(ValueError) as exc:
        audit_case(p, source_sha=SHA, scenario='nominal')
    assert str(exc.value) == diagnostic
    assert isinstance(exc.value.__cause__, OverflowError)
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['status'] == 'incomplete'
    assert sweep['cases']['nominal']['reason'] == diagnostic
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


def test_case_localizes_raw_trace_validation_failure(tmp_path):
    p = tmp_path/'nominal'
    report = make_case(p)
    trace = p/'raw.csv'
    fixture_trace(trace, {'time_s': 0})
    report['telemetry_sha256']['raw'] = digest(trace)
    (p/'summary.json').write_text(json.dumps(report))
    with pytest.raises(ValueError, match=r'\[trace: raw\]') as exc:
        audit_case(p, source_sha=SHA, scenario='nominal')
    assert isinstance(exc.value.__cause__, ValueError)
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['status'] == 'incomplete'
    assert sweep['cases']['nominal']['reason'] == str(exc.value)
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('stage', ['hash', 'audit'])
def test_case_localizes_raw_trace_io_failure(tmp_path, monkeypatch, stage):
    import surgiguard.native_sweep as sweep_module
    p = tmp_path/'nominal'
    make_case(p)
    name = 'digest' if stage == 'hash' else 'audit_trace'
    original = getattr(sweep_module, name)
    def fail_raw(path, *args, **kwargs):
        if path.name == 'raw.csv':
            raise OSError('synthetic raw I/O failure')
        return original(path, *args, **kwargs)
    monkeypatch.setattr(sweep_module, name, fail_raw)
    with pytest.raises(ValueError, match=r'\[trace: raw\]') as exc:
        audit_case(p, source_sha=SHA, scenario='nominal')
    assert isinstance(exc.value.__cause__, OSError)
    sweep = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert sweep['cases']['nominal']['status'] == 'incomplete'
    assert sweep['cases']['nominal']['reason'] == str(exc.value)
    assert not sweep['all_traces_audited'] and not sweep['all_contact_qualified']


@pytest.mark.parametrize('reported_speed', [0., .005])
def test_first_native_speed_uses_registered_origin(tmp_path, reported_speed):
    p = tmp_path/'trace.csv'
    fixture_trace(p)
    with p.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        row['actual_z_m'] = '.19801'
    rows[0]['actual_speed_m_s'] = str(reported_speed)
    with p.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    if reported_speed == 0.:
        with pytest.raises(ValueError, match='actual speed inconsistent with position samples at row 1'):
            audit_trace(p, 'nominal')
    else:
        assert audit_trace(p, 'nominal')[0]['peak_actual_speed_m_s'] == pytest.approx(.005)


@pytest.mark.parametrize('count', ['01', '00', '1'])
def test_native_contact_count_canonical(tmp_path, count):
    p = tmp_path/'trace.csv'
    fixture_trace(p, {'contacts': count})
    if count == '1':
        assert audit_trace(p, 'nominal')[0]['contact_phase_observed']
    else:
        with pytest.raises(ValueError, match='invalid contact count at row 751'):
            audit_trace(p, 'nominal')


def test_raw_hold_diagnostic_is_localized_in_sweep(tmp_path, monkeypatch):
    import surgiguard.native_sweep as sweep_module
    p = tmp_path/'nominal'
    make_case(p)
    original = sweep_module.audit_trace
    def audit(path, scenario, **kwargs):
        measured, mask = original(path, scenario, **kwargs)
        if path.name == 'raw.csv':
            measured['feedback_hold_samples'] = 1
        return measured, mask
    monkeypatch.setattr(sweep_module, 'audit_trace', audit)
    diagnostic = 'feedback hold in raw mode [trace: raw]'
    with pytest.raises(ValueError) as exc:
        audit_case(p, source_sha=SHA, scenario='nominal')
    assert str(exc.value) == diagnostic
    result = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert result['cases']['nominal']['status'] == 'incomplete'
    assert result['cases']['nominal']['reason'] == diagnostic
    assert not result['all_traces_audited'] and not result['all_contact_qualified']


@pytest.mark.parametrize('size', [0, 65536, 65537, 131089])
def test_evidence_digest_chunk_boundaries(tmp_path, monkeypatch, size):
    import hashlib
    from pathlib import Path
    path = tmp_path/'evidence.bin'
    payload = (bytes(range(256)) * ((size + 255)//256))[:size]
    path.write_bytes(payload)
    def reject_full_read(self):
        raise AssertionError('evidence hashing must not use read_bytes')
    monkeypatch.setattr(Path, 'read_bytes', reject_full_read)
    assert digest(path) == hashlib.sha256(payload).hexdigest()


def test_model_hash_mismatch_localizes_sweep_failure(tmp_path):
    root = tmp_path/'nominal'
    make_case(root)
    (root/'contact.xml').write_text('<changed/>')
    with pytest.raises(ValueError, match=r'model hash mismatch \[evidence: model\]'):
        audit_case(root, source_sha=SHA, scenario='nominal')
    result = run_sweep(tmp_path, source_sha=SHA, audit_only=True)
    assert result['cases']['nominal']['status'] == 'incomplete'
    assert result['cases']['nominal']['reason'] == 'model hash mismatch [evidence: model]'
    assert not result['all_traces_audited']
    assert not result['all_contact_qualified']
