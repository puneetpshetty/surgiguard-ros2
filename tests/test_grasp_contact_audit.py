import csv
import json

import pytest

from surgiguard import grasp_contact_audit as a

SHA='a'*40


def make_trace(path, mode, scenario='near', mutation=None):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=a.FIELDS); w.writeheader()
        for i,phase in enumerate(a.PHASES):
            u=max(0,min(1,(i-249)/500))
            grip=mode!='open' and phase!='release'
            contact=scenario=='near' and grip and phase=='load'
            row=dict.fromkeys(a.FIELDS,0.)
            row.update(time_s=(i+1)*a.DT,phase=phase,wrist_z_m=.117+.008*u,
                needle_z_m=.142+(.008*u if mode!='open' else 0),
                left_N=.05 if grip else 0,right_N=.05 if grip else 0,
                load_N=.005 if phase=='load' else 0,guarded=contact and mode=='limited',
                surrogate_N=(.15 if mode=='closed' else .08) if contact else 0)
            if i==750 and mutation:
                if mutation=='short': break
                row.update(mutation)
            w.writerow(row)


@pytest.mark.parametrize('mode',a.MODES)
def test_trace(tmp_path,mode):
    p=tmp_path/'trace.csv'; make_trace(p,mode)
    result=a.audit_trace(p,mode)
    assert result['samples']==1100
    assert result['contact_samples']==(0 if mode=='open' else 100)
    assert result['force_exceedance_samples']==(100 if mode=='closed' else 0)


@pytest.mark.parametrize('mutation',[{'time_s':0},{'phase':'carry'},{'load_N':0},
    {'left_N':-1},{'slip_m':-1},{'mount_m':float('inf')},{'surrogate_N':float('nan')},
    {'guarded':'yes'},{'guarded':True},'short'])
def test_bad_trace(tmp_path,mutation):
    p=tmp_path/'trace.csv'; make_trace(p,'closed',mutation=mutation)
    with pytest.raises(ValueError): a.audit_trace(p,'closed')


def make_case(root):
    root.mkdir(); base=root/'base.xml'; base.write_text('base')
    r=dict(source_sha=SHA,base_model_sha256=a.digest(base),cases={})
    for scenario in a.SCENARIOS:
        folder=root/scenario; folder.mkdir(); model=folder/'contact.xml'; model.write_text(scenario)
        case=dict(model_sha256=a.digest(model),metrics={},telemetry_sha256={})
        for mode in a.MODES:
            p=folder/f'{mode}.csv'; make_trace(p,mode,scenario)
            case['metrics'][mode]=a.audit_trace(p,mode); case['telemetry_sha256'][mode]=a.digest(p)
        r['cases'][scenario]=case
    (root/'summary.json').write_text(json.dumps(r)); return r,base


def test_audit(tmp_path):
    root=tmp_path/'case'; _,base=make_case(root)
    result=a.audit(root,source_sha=SHA,base_model=base)
    assert result['trace_integrity']=='audited' and result['performance']['qualified']
    assert not result['release_ready']


@pytest.mark.parametrize('bad',['revision','base','model','trace','metric','mode','scenario','same_model'])
def test_bad_case(tmp_path,bad):
    root=tmp_path/'case'; r,base=make_case(root)
    case=r['cases']['near']
    if bad=='revision': r['source_sha']='b'*40
    if bad=='base': base.write_text('wrong')
    if bad=='model': (root/'near/contact.xml').write_text('wrong')
    if bad=='trace': (root/'near/open.csv').write_text('wrong')
    if bad=='metric': case['metrics']['closed']['samples']=True
    if bad=='mode': del case['metrics']['limited']
    if bad=='scenario': del r['cases']['far']
    if bad=='same_model':
        (root/'near/contact.xml').write_text('far'); case['model_sha256']=r['cases']['far']['model_sha256']
    (root/'summary.json').write_text(json.dumps(r))
    with pytest.raises(ValueError): a.audit(root,source_sha=SHA,base_model=base)


@pytest.mark.parametrize('scenario,mode,field,value',[
    ('far','closed','needle_carry_m',0),('far','limited','carry_peak_slip_m',.003),
    ('far','open','needle_carry_m',.003),('far','open','contact_samples',1),
    ('near','open','simultaneous_grasp_contact_samples',1),('near','closed','simultaneous_grasp_contact_samples',0),
    ('near','limited','simultaneous_grasp_contact_samples',0),('near','closed','force_exceedance_samples',0),
    ('near','limited','guard_samples',0),('near','limited','force_exceedance_samples',1),
    ('near','limited','release_final_contact_N',.02)])
def test_gate(tmp_path,scenario,mode,field,value):
    root=tmp_path/'case'; r,_=make_case(root)
    cases={name:case['metrics'] for name,case in r['cases'].items()}
    cases[scenario][mode][field]=value
    result=a.qualify(cases)
    assert not result['qualified'] and result['blockers']


@pytest.mark.parametrize('wrist',[0.,-.008,.004,.012])
def test_retention_requires_matched_wrist_motion(tmp_path,wrist):
    root=tmp_path/'case'; r,_=make_case(root)
    cases={name:case['metrics'] for name,case in r['cases'].items()}
    cases['far']['closed']['wrist_carry_m']=wrist
    result=a.qualify(cases)
    assert not result['qualified']
    assert 'far_closed_retention' in result['blockers']


@pytest.mark.parametrize('field,value',[('wrist_carry_m',0.),('wrist_carry_m',-.008),('wrist_carry_m',.003),('carry_bilateral_fraction',.2),('load_bilateral_fraction',.2)])
def test_open_control_must_be_exercised(tmp_path,field,value):
    root=tmp_path/'case'; r,_=make_case(root)
    cases={name:case['metrics'] for name,case in r['cases'].items()}
    cases['far']['open'][field]=value
    result=a.qualify(cases)
    assert not result['qualified']
    assert 'far_open_negative_control' in result['blockers']


@pytest.mark.parametrize('scenario,mode,field,value,blocker',[
    ('far','limited','guard_samples',1,'far_guard_inactive'),
    ('near','closed','peak_surrogate_N',.10,'near_raw_force_challenge')])
def test_force_control_qualification(tmp_path,scenario,mode,field,value,blocker):
    root=tmp_path/'case'; r,_=make_case(root)
    cases={name:case['metrics'] for name,case in r['cases'].items()}
    cases[scenario][mode][field]=value
    result=a.qualify(cases)
    assert not result['qualified'] and blocker in result['blockers']


@pytest.mark.parametrize('peak,expected',[(.11,False),(.10,True),(.10+1e-9,True)])
def test_limited_peak_consistency(tmp_path,peak,expected):
    root=tmp_path/'case'; r,_=make_case(root)
    cases={name:case['metrics'] for name,case in r['cases'].items()}
    cases['near']['limited']['peak_surrogate_N']=peak
    result=a.qualify(cases)
    assert result['checks']['near_limited_sample_force'] is expected
    assert result['qualified'] is expected


@pytest.mark.parametrize('mode',['closed','limited'])
@pytest.mark.parametrize('field,value',[('closure_bilateral',False),('load_bilateral_fraction',.89),('load_peak_slip_m',.003)])
def test_near_loaded_retention(tmp_path,mode,field,value):
    root=tmp_path/'case'; r,_=make_case(root)
    cases={name:case['metrics'] for name,case in r['cases'].items()}
    cases['near'][mode][field]=value
    result=a.qualify(cases)
    assert not result['qualified'] and 'near_loaded_retention' in result['blockers']


@pytest.mark.parametrize('field,value',[('closure_bilateral',True),('wrist_carry_m',0.),('needle_carry_m',.002),('needle_carry_m',-.002),('carry_bilateral_fraction',.2),('load_bilateral_fraction',.2)])
def test_near_open_exercised(tmp_path,field,value):
    root=tmp_path/'case'; r,_=make_case(root)
    cases={name:case['metrics'] for name,case in r['cases'].items()}
    cases['near']['open'][field]=value
    result=a.qualify(cases)
    assert not result['qualified'] and 'near_open_exercised' in result['blockers']


def test_malformed_csv_quoting(tmp_path):
    p=tmp_path/'trace.csv'; make_trace(p,'closed')
    original=p.read_text()
    p.write_text(original.replace('closure', '\"closure\"x', 1))
    with pytest.raises(csv.Error):
        a.audit_trace(p,'closed')
