import json
from pathlib import Path

import pytest

from surgiguard import release_validation as r

SHA = 'a'*40


def integrated():
    return dict(source_sha=SHA,protocol_complete=True,completion_gate=dict(complete=True,
        blockers=[],checks=dict.fromkeys(r.CHECKS,True)))


def native():
    raw=dict(contact_phase_observed=True,native_force_exceedances=1,actual_boundary_violations=0)
    combined=dict(contact_phase_observed=True,native_force_exceedances=0,actual_boundary_violations=0)
    return dict(source_sha=SHA,all_traces_audited=True,all_contact_qualified=True,cases={name:dict(status='audited',
        metrics=dict(raw=raw.copy(),combined=combined.copy())) for name in r.SCENARIOS})


@pytest.mark.parametrize('bad',['revision','missing','false','blockers','extra','truthy','malformed'])
def test_integrated_gate(bad):
    x=integrated()
    if bad=='revision': x['source_sha']='b'*40
    if bad=='missing': del x['completion_gate']['checks'][r.CHECKS[0]]
    if bad=='false': x['protocol_complete']=False
    if bad=='blockers': x['completion_gate']['blockers']=['failure']
    if bad=='extra': x['completion_gate']['checks']['extra']=True
    if bad=='truthy': x['completion_gate']['checks'][r.CHECKS[0]]=1
    if bad=='malformed': x['completion_gate']=[]
    assert not r.integrated_pass(x,SHA)


def test_integrated_valid():
    assert r.integrated_pass(integrated(),SHA)


@pytest.mark.parametrize('bad',['contact','challenge','force','boundary','missing','invalid','bool'])
def test_native_gate(bad):
    x=native(); case=x['cases']['noisy']; raw=case['metrics']['raw']; combined=case['metrics']['combined']
    if bad=='contact': combined['contact_phase_observed']=False
    if bad=='challenge': raw['native_force_exceedances']=0
    if bad=='force': combined['native_force_exceedances']=1
    if bad=='boundary': combined['actual_boundary_violations']=1
    if bad=='missing': del x['cases']['noisy']
    if bad=='invalid': case['status']='incomplete'
    if bad=='bool': combined['native_force_exceedances']=False
    assert not r.native_performance(x)['qualified']


def test_native_valid():
    assert r.native_performance(native())['qualified']


@pytest.mark.parametrize('failure',[None,'full_execution_oserror','full_execution_missing','full_execution_nonzero','full_execution_bool','full_execution_null','full_regression','integrated','native_sweep','junit','model','contact','raw_contact_loss','combined_contact_loss','performance','grasp_contact','grasp_integrity','grasp_performance','grasp_revision','native_revision','native_revision_missing','native_missing_case','native_extra_case','native_incomplete_case','native_missing_mode','native_extra_mode','native_invalid_mode','native_missing_model','native_missing_flags','native_trace_flag_false','native_malformed','junit_null','junit_list','junit_oserror','junit_valueerror','junit_typeerror','junit_keyerror','junit_overflowerror','junit_recursionerror','integrated_nan','integrated_inf','integrated_neg_inf','integrated_duplicate','integrated_float_overflow','integrated_negative_float_overflow','native_oserror','native_valueerror','native_keyerror','native_typeerror','native_overflowerror','native_recursionerror'])
def test_release_orchestration(tmp_path,monkeypatch,failure):
    root=tmp_path/'repo'; root.mkdir(); out=tmp_path/'results'; calls=[]
    def verify(path,sha):
        assert path==root and sha==SHA; calls.append('verify')
    def execute(argv,**kwargs):
        job=kwargs['log'].stem; calls.append(job)
        assert kwargs['cwd']==root and kwargs['env']['PYTEST_DISABLE_PLUGIN_AUTOLOAD']=='1'
        from surgiguard.evidence_inventory import EXPERIMENTS
        expected_timeout = 1800 * (2 + len(EXPERIMENTS)) + 60 if job == 'integrated' else 1800
        assert kwargs['timeout'] == expected_timeout
        if job=='full_regression':
            assert 'tests' in argv and 'addopts=' in argv
            if failure=='full_execution_oserror': raise OSError('log unavailable')
            if failure=='full_execution_missing': return dict(status='passed')
            if failure=='full_execution_nonzero': return dict(status='passed',returncode=1)
            if failure=='full_execution_bool': return dict(status='passed',returncode=False)
            if failure=='full_execution_null': return None
        if job=='integrated':
            p=out/'integrated'; p.mkdir()
            payload=integrated()
            constants={'integrated_nan':float('nan'),'integrated_inf':float('inf'),
                       'integrated_neg_inf':float('-inf')}
            if failure in constants: payload['unexpected_metric']=constants[failure]
            encoded = json.dumps(payload)
            if failure == 'integrated_duplicate':
                encoded = encoded.replace('"protocol_complete": true',
                                          '"protocol_complete": false, "protocol_complete": true')
            if failure in ('integrated_float_overflow','integrated_negative_float_overflow'):
                token = '-1e999' if failure == 'integrated_negative_float_overflow' else '1e999'
                encoded = encoded[:-1] + ', "unexpected_metric": ' + token + '}'
            (p/'validation.json').write_text(encoded)
        if job=='native_sweep':
            for name in r.SCENARIOS:
                p=out/'native'/name; p.mkdir(parents=True)
                if not (failure=='native_missing_model' and name=='noisy'):
                    (p/'contact.xml').write_text(name if failure=='model' else 'model')
        return dict(status='failed' if job==failure else 'passed',returncode=int(job==failure))
    def audit(path,**kwargs):
        assert calls[-1]=='verify' and kwargs==dict(source_sha=SHA,audit_only=True)
        errors = dict(native_oserror=OSError, native_valueerror=ValueError,
                      native_keyerror=KeyError, native_typeerror=TypeError,
                      native_overflowerror=OverflowError, native_recursionerror=RecursionError)
        if failure in errors:
            raise errors[failure]('invalid native evidence')
        x=native()
        if failure=='native_revision': x['source_sha']='b'*40
        if failure=='native_revision_missing': del x['source_sha']
        if failure=='contact': x['all_contact_qualified']=False
        if failure=='native_trace_flag_false': x['all_traces_audited']=False
        if failure in ('raw_contact_loss','combined_contact_loss'):
            mode = failure.split('_')[0]
            x['cases']['noisy']['metrics'][mode]['contact_phase_observed']=False
        if failure=='performance': x['cases']['nominal']['metrics']['combined']['native_force_exceedances']=1
        if failure=='native_missing_case': del x['cases']['noisy']
        if failure=='native_extra_case': x['cases']['unregistered']=dict(status='audited')
        if failure=='native_incomplete_case': x['cases']['noisy']['status']='incomplete'
        if failure=='native_missing_mode': del x['cases']['noisy']['metrics']['raw']
        if failure=='native_extra_mode': x['cases']['noisy']['metrics']['unregistered']={}
        if failure=='native_invalid_mode': x['cases']['noisy']['metrics']['raw']=None
        if failure=='native_missing_flags':
            del x['all_traces_audited']; del x['all_contact_qualified']
        if failure=='native_malformed': return None
        return x
    def grasp(path, checkout, sha):
        assert calls[-1]=='verify' and path==out/'grasp' and checkout==root and sha==SHA
        return dict(source_sha='b'*40 if failure=='grasp_revision' else SHA,
                    trace_integrity='incomplete' if failure=='grasp_integrity' else 'audited',
                    performance=dict(qualified=failure!='grasp_performance',
                        blockers=[],checks=dict.fromkeys(r.GRASP_CHECKS,True)))
    monkeypatch.setattr(r,'grasp_evidence',grasp)
    monkeypatch.setattr(r,'run_sweep',audit)
    def junit(p):
        if failure=='junit_oserror': raise OSError('unreadable evidence')
        if failure=='junit_valueerror': raise ValueError('invalid evidence')
        if failure=='junit_typeerror': raise TypeError('invalid evidence')
        if failure=='junit_keyerror': raise KeyError('missing evidence field')
        if failure=='junit_overflowerror': raise OverflowError('invalid evidence')
        if failure=='junit_recursionerror': raise RecursionError('invalid evidence')
        return None if failure=='junit_null' else [] if failure=='junit_list' else dict(status='incomplete' if failure=='junit' else 'passed')
    report=r.run_release(root,out,source_sha=SHA,verify=verify,execute=execute,junit=junit)
    assert calls==['verify','full_regression','integrated','native_sweep','grasp_contact','verify','verify']
    assert report['automated_checks_complete'] is (failure is None)
    if failure is None:
        assert report['integrated_evidence'] == integrated()
    if failure in ('full_execution_oserror','full_execution_missing','full_execution_nonzero',
                   'full_execution_bool','full_execution_null'):
        assert report['execution']['full_regression']['status'] == 'execution_error'
        assert report['checks']['full_regression'] is False
        assert 'full_regression' in report['blockers']
        assert report['checks']['native_sample_performance'] is True
        assert report['checks']['grasp_sample_performance'] is True
    if failure == 'integrated':
        assert report['integrated_evidence'] == integrated()
        assert not report['checks']['integrated_protocol']
    if failure in ('native_revision','native_revision_missing','native_missing_case',
                   'native_extra_case','native_incomplete_case','native_missing_mode',
                   'native_extra_mode','native_invalid_mode'):
        for key in ('native_trace_integrity','native_matched_model','native_contact','native_sample_performance'):
            assert report['checks'][key] is False and key in report['blockers']
    if failure in ('integrated_nan','integrated_inf','integrated_neg_inf','integrated_duplicate','integrated_float_overflow','integrated_negative_float_overflow'):
        assert report['integrated_evidence'] is None
        assert report['checks']['integrated_protocol'] is False
        assert 'integrated_protocol' in report['blockers']
        assert report['checks']['native_sample_performance'] is True
        assert report['checks']['grasp_sample_performance'] is True
    if failure=='grasp_contact':
        assert report['checks']['grasp_sample_performance'] is False
        assert 'grasp_sample_performance' in report['blockers']
        assert report['checks']['grasp_trace_integrity'] is True
    if failure=='native_sweep':
        assert report['checks']['native_sample_performance'] is False
        assert 'native_sample_performance' in report['blockers']
        assert report['checks']['native_trace_integrity'] is True
    if failure in ('model','native_missing_model'):
        assert report['checks']['native_matched_model'] is False
        assert report['checks']['native_sample_performance'] is False
        assert 'native_sample_performance' in report['blockers']
        assert report['checks']['native_trace_integrity'] is True
    if failure in ('contact','native_missing_flags','native_trace_flag_false'):
        assert report['checks']['native_sample_performance'] is False
        assert 'native_sample_performance' in report['blockers']
    if failure in ('raw_contact_loss','combined_contact_loss'):
        assert report['checks']['native_contact'] is False
        assert report['checks']['native_sample_performance'] is False
        assert report['checks']['native_trace_integrity'] is True
        assert report['checks']['native_matched_model'] is True
        assert 'native_contact' in report['blockers']
    if failure in ('junit_null','junit_list','junit_oserror','junit_valueerror','junit_typeerror','junit_keyerror','junit_overflowerror','junit_recursionerror'):
        assert report['checks']['full_regression'] is False
        assert 'full_regression' in report['blockers']
        assert report['checks']['native_sample_performance'] is True
        assert report['checks']['grasp_sample_performance'] is True
    if failure in ('native_oserror','native_valueerror','native_keyerror','native_typeerror','native_overflowerror','native_recursionerror'):
        for key in ('native_trace_integrity','native_matched_model','native_contact','native_sample_performance'):
            assert report['checks'][key] is False and key in report['blockers']
        assert 'invalid native evidence' in report['native_audit']['reason']
        assert report['checks']['grasp_trace_integrity'] is True
        assert report['checks']['grasp_sample_performance'] is True
    assert report['release_ready'] is False and report['pending_manual_checks']
    assert report==json.loads((out/'release_validation.json').read_text())


@pytest.mark.parametrize('kind',['nested','ancestor','same','invalid_sha','timeout','existing'])
def test_invalid_protocol(tmp_path,kind):
    root=tmp_path/'repo'; root.mkdir(); out=tmp_path/'result'; sha=SHA; timeout=1
    if kind=='nested': out=root/'result'
    if kind=='ancestor': out=tmp_path
    if kind=='same': out=root
    if kind=='invalid_sha': sha='bad'
    if kind=='timeout': timeout=0
    if kind=='existing': out.mkdir()
    with pytest.raises((ValueError,FileExistsError)):
        r.run_release(root,out,source_sha=sha,timeout=timeout,verify=lambda *a:None,
                      execute=lambda *a,**k:pytest.fail('unexpected execution'),junit=lambda p:{})


def test_environment(tmp_path,monkeypatch):
    monkeypatch.setenv('PYTEST_ADDOPTS','-k skip'); monkeypatch.setenv('PYTHONOPTIMIZE','2')
    env=r.isolated_env(tmp_path)
    assert 'PYTEST_ADDOPTS' not in env and 'PYTHONOPTIMIZE' not in env
    assert env['PYTHONPATH']==str(tmp_path) and env['GIT_NO_REPLACE_OBJECTS']=='1'


@pytest.mark.parametrize('report',[None, [], {}, {'source_sha': SHA},
    {'source_sha': SHA, 'trace_integrity': 'audited', 'performance': None},
    {'source_sha': SHA, 'trace_integrity': 'audited', 'performance': {'qualified': 1}}])
def test_grasp_checks_fail_closed(report):
    assert not r.grasp_checks(report,SHA)['grasp_sample_performance']


def test_missing_grasp_evidence(tmp_path):
    report=r.grasp_evidence(tmp_path/'missing',tmp_path,SHA)
    assert report['trace_integrity']=='incomplete'
    assert not any(r.grasp_checks(report,SHA).values())
    assert report['release_ready'] is False


@pytest.mark.parametrize('bad',[None,'missing','extra','false','truthy','blockers','no_checks'])
def test_grasp_qualification_details(bad):
    performance=dict(qualified=True,blockers=[],checks=dict.fromkeys(r.GRASP_CHECKS,True))
    key=r.GRASP_CHECKS[0]
    if bad=='missing': del performance['checks'][key]
    if bad=='extra': performance['checks']['extra']=True
    if bad=='false': performance['checks'][key]=False
    if bad=='truthy': performance['checks'][key]=1
    if bad=='blockers': performance['blockers']=[key]
    if bad=='no_checks': del performance['checks']
    report=dict(source_sha=SHA,trace_integrity='audited',performance=performance)
    assert r.grasp_checks(report,SHA)==dict(grasp_trace_integrity=True,grasp_sample_performance=bad is None)


@pytest.mark.parametrize('bad',[None,-1,False,0.0,'0'])
def test_native_raw_companion_counter_invalid(bad):
    x=native()
    raw=x['cases']['noisy']['metrics']['raw']
    if bad is None:
        del raw['actual_boundary_violations']
    else:
        raw['actual_boundary_violations']=bad
    assert not r.native_performance(x)['qualified']


@pytest.mark.parametrize('level',['report','cases','case','metrics','raw','combined'])
@pytest.mark.parametrize('bad',[None, [], 1])
def test_native_malformed_mapping(level,bad):
    x=native()
    if level=='report': x=bad
    elif level=='cases': x['cases']=bad
    elif level=='case': x['cases']['noisy']=bad
    elif level=='metrics': x['cases']['noisy']['metrics']=bad
    else: x['cases']['noisy']['metrics'][level]=bad
    result=r.native_performance(x)
    assert not result['qualified']
    assert set(result['cases'])==set(r.SCENARIOS)


@pytest.mark.parametrize('extra',[None, {}, {'status': 'audited'}])
def test_native_unregistered_scenario(extra):
    x=native()
    x['cases']['unregistered']=extra
    result=r.native_performance(x)
    assert not result['qualified']
    assert set(result['cases'])==set(r.SCENARIOS)
    assert all(all(case.values()) for case in result['cases'].values())


@pytest.mark.parametrize('name', r.SCENARIOS)
@pytest.mark.parametrize('extra', [None, {}, {'contact_phase_observed': True}])
def test_native_unregistered_controller_mode(name, extra):
    x=native()
    x['cases'][name]['metrics']['unregistered']=extra
    result=r.native_performance(x)
    assert not result['qualified']
    assert set(result['cases'])==set(r.SCENARIOS)
    assert all(all(case.values()) for case in result['cases'].values())


def test_deep_integrated_json_fails_closed(tmp_path):
    path = tmp_path / 'validation.json'
    path.write_text('[' * 10000 + '0' + ']' * 10000, encoding='utf-8')
    assert r._read_json(path) is None


def test_grasp_audit_recursion_fails_closed(tmp_path, monkeypatch):
    from surgiguard import grasp_contact_audit

    def audit(*args, **kwargs):
        raise RecursionError('invalid grasp evidence')

    monkeypatch.setattr(grasp_contact_audit, 'audit', audit)
    report = r.grasp_evidence(tmp_path/'grasp', tmp_path, SHA)
    assert report['source_sha'] == SHA
    assert report['reason'] == 'invalid grasp evidence'
    assert not any(r.grasp_checks(report, SHA).values())
    assert report['release_ready'] is False


def test_release_rejects_checkout_change_during_audits(tmp_path, monkeypatch):
    root = tmp_path/'repo'; root.mkdir()
    out = tmp_path/'results'
    calls = []
    def verify(path, sha):
        calls.append((path, sha))
        if len(calls) == 3:
            raise ValueError('checkout changed during audit')
    monkeypatch.setattr(r, 'run_sweep', lambda *a, **k: {})
    monkeypatch.setattr(r, 'grasp_evidence', lambda *a, **k: {})
    with pytest.raises(ValueError, match='checkout changed during audit'):
        r.run_release(root, out, source_sha=SHA, verify=verify,
                      execute=lambda *a, **k: dict(status='passed', returncode=0),
                      junit=lambda p: {})
    assert len(calls) == 3
    assert not (out/'release_validation.json').exists()


def test_release_report_publication_failure(tmp_path, monkeypatch):
    root = tmp_path/'repo'; root.mkdir()
    out = tmp_path/'results'
    monkeypatch.setattr(r, 'run_sweep', lambda *a, **k: {})
    monkeypatch.setattr(r, 'grasp_evidence', lambda *a, **k: {})
    def fail_replace(self, target):
        assert self.name == 'release_validation.json.tmp'
        assert json.loads(self.read_text())['source_sha'] == SHA
        raise OSError('publication failed')
    monkeypatch.setattr(Path, 'replace', fail_replace)
    with pytest.raises(OSError, match='publication failed'):
        r.run_release(root, out, source_sha=SHA, verify=lambda *a: None,
                      execute=lambda *a, **k: dict(status='passed', returncode=0),
                      junit=lambda p: {})
    assert not (out/'release_validation.json').exists()
    assert not (out/'release_validation.json.tmp').exists()



def test_release_preserves_existing_staging_file(tmp_path, monkeypatch):
    root = tmp_path/'repo'; root.mkdir()
    out = tmp_path/'results'
    staging = out/'release_validation.json.tmp'
    def execute(*args, **kwargs):
        staging.write_text('independent staging file', encoding='utf-8')
        return dict(status='passed', returncode=0)
    monkeypatch.setattr(r, 'run_sweep', lambda *a, **k: {})
    monkeypatch.setattr(r, 'grasp_evidence', lambda *a, **k: {})
    with pytest.raises(FileExistsError):
        r.run_release(root, out, source_sha=SHA, verify=lambda *a: None,
                      execute=execute, junit=lambda p: {})
    assert staging.read_text(encoding='utf-8') == 'independent staging file'
    assert not (out/'release_validation.json').exists()


def test_release_does_not_unlink_staging_after_success(tmp_path, monkeypatch):
    root = tmp_path/'repo'; root.mkdir()
    out = tmp_path/'results'
    staging = out/'release_validation.json.tmp'
    monkeypatch.setattr(r, 'run_sweep', lambda *a, **k: {})
    monkeypatch.setattr(r, 'grasp_evidence', lambda *a, **k: {})
    replace = Path.replace
    def replace_and_recreate(self, target):
        result = replace(self, target)
        self.write_text('new independent staging file', encoding='utf-8')
        return result
    monkeypatch.setattr(Path, 'replace', replace_and_recreate)
    report = r.run_release(root, out, source_sha=SHA, verify=lambda *a: None,
                           execute=lambda *a, **k: dict(status='passed', returncode=0),
                           junit=lambda p: {})
    assert staging.read_text(encoding='utf-8') == 'new independent staging file'
    assert json.loads((out/'release_validation.json').read_text()) == report


def test_release_preserves_publication_error_when_cleanup_fails(tmp_path, monkeypatch):
    root = tmp_path/'repo'; root.mkdir()
    out = tmp_path/'results'
    monkeypatch.setattr(r, 'run_sweep', lambda *a, **k: {})
    monkeypatch.setattr(r, 'grasp_evidence', lambda *a, **k: {})
    def fail_replace(self, target):
        raise OSError('publication failed')
    def fail_unlink(self, *args, **kwargs):
        raise PermissionError('cleanup denied')
    monkeypatch.setattr(Path, 'replace', fail_replace)
    monkeypatch.setattr(Path, 'unlink', fail_unlink)
    with pytest.raises(OSError, match='publication failed') as error:
        r.run_release(root, out, source_sha=SHA, verify=lambda *a: None,
                      execute=lambda *a, **k: dict(status='passed', returncode=0),
                      junit=lambda p: {})
    if hasattr(error.value, 'add_note'):
        assert 'cleanup denied' in error.value.__notes__[0]
    assert not (out/'release_validation.json').exists()


def test_integrated_json_nonregular_path_not_read(tmp_path, monkeypatch):
    path = tmp_path / 'validation.json'
    path.mkdir()
    def unexpected_read(*args, **kwargs):
        pytest.fail('nonregular evidence must not be read')
    monkeypatch.setattr(Path, 'read_text', unexpected_read)
    assert r._read_json(path) is None


@pytest.mark.parametrize('path', [None, 42, 'validation.json'])
def test_integrated_json_invalid_path_type(path):
    assert r._read_json(path) is None
