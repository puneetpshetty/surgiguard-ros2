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
    return dict(all_traces_audited=True,all_contact_qualified=True,cases={name:dict(status='audited',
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


@pytest.mark.parametrize('failure',[None,'full_regression','integrated','native_sweep','junit','model','contact','performance'])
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
        if job=='full_regression': assert 'tests' in argv and 'addopts=' in argv
        if job=='integrated':
            p=out/'integrated'; p.mkdir(); (p/'validation.json').write_text(json.dumps(integrated()))
        if job=='native_sweep':
            for name in r.SCENARIOS:
                p=out/'native'/name; p.mkdir(parents=True)
                (p/'contact.xml').write_text(name if failure=='model' else 'model')
        return dict(status='failed' if job==failure else 'passed',returncode=int(job==failure))
    def audit(path,**kwargs):
        assert calls[-1]=='verify' and kwargs==dict(source_sha=SHA,audit_only=True)
        x=native()
        if failure=='contact': x['all_contact_qualified']=False
        if failure=='performance': x['cases']['nominal']['metrics']['combined']['native_force_exceedances']=1
        return x
    monkeypatch.setattr(r,'run_sweep',audit)
    report=r.run_release(root,out,source_sha=SHA,verify=verify,execute=execute,
        junit=lambda p:dict(status='incomplete' if failure=='junit' else 'passed'))
    assert calls==['verify','full_regression','integrated','native_sweep','verify']
    assert report['automated_checks_complete'] is (failure is None)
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
