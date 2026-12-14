import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from surgiguard.articulated_grasp import TOTAL, phase_command
from surgiguard.grasp_contact import OFFSETS, MODES, build_contact_model, guarded_target, contact_summary, run_trial

BASE='<mujoco><worldbody><body name="a_wrist_yaw_frame"><geom name="a_jaw_right_pad" contype="1" conaffinity="2"/><geom name="a_jaw_left_pad" contype="1" conaffinity="2"/></body></worldbody><keyframe/></mujoco>'


@pytest.mark.parametrize('scenario',OFFSETS)
def test_model(tmp_path,scenario):
    source=tmp_path/'base.xml'; source.write_text(BASE); out=tmp_path/'out.xml'
    build_contact_model(source,out,scenario=scenario)
    root=ET.parse(out).getroot(); needle=root.find(".//geom[@name='free_needle_geom']")
    mount=root.find(".//body[@name='grasp_mount']")
    assert source.read_text()==BASE and root.find('equality') is None
    assert needle.get('contype')==needle.get('conaffinity')=='24'
    assert float(mount.get('pos').split()[2])==pytest.approx(.142+OFFSETS[scenario])
    assert mount.find('joint').get('name')=='grasp_mount_slide'
    assert mount.find('geom').get('contype')=='16'
    assert root.find(".//geom[@name='a_jaw_left_pad']").get('conaffinity')=='10'
    with pytest.raises(ValueError): build_contact_model(source,out,scenario=scenario)


def test_invalid_scenario(tmp_path):
    with pytest.raises(ValueError): build_contact_model(tmp_path/'base',tmp_path/'out',scenario='bad')


@pytest.mark.parametrize('requested,current,force,limited,expected',[(.11,.105,.1,True,.105),(.11,.105,.09,True,.11),(.10,.105,.2,True,.10),(.11,.105,.2,False,.11)])
def test_guard(requested,current,force,limited,expected):
    assert guarded_target(requested,current,force,limited=limited)==pytest.approx(expected)


@pytest.mark.parametrize('force,limited',[(-1,True),(float('nan'),True),(0,1)])
def test_invalid_guard(force,limited):
    with pytest.raises(ValueError): guarded_target(.11,.105,force,limited=limited)


def trace():
    return [dict(phase=phase_command(i,'closed')[0],time_s=(i+1)*.002,slip_m=.001,
        needle_z_m=.142,wrist_z_m=.117,left_N=.05,right_N=.05,surrogate_N=.2 if 500<=i<510 else 0.,mount_m=.001,guarded=500<=i<510) for i in range(TOTAL)]


def test_summary():
    r=contact_summary(trace())
    assert r['contact_samples']==r['transport_contact_samples']==r['simultaneous_grasp_contact_samples']==r['guard_samples']==10
    assert r['force_exceedance_samples']==10 and r['force_impulse_N_s']==pytest.approx(.004)
    assert r['final_surrogate_N']==0 and r['peak_mount_displacement_m']==.001


def test_no_grasp():
    rows=trace()
    for row in rows: row['left_N']=0.
    assert contact_summary(rows)['simultaneous_grasp_contact_samples']==0


@pytest.mark.parametrize('field,value',[('surrogate_N',-1),('surrogate_N',float('nan')),('mount_m',float('inf'))])
def test_bad_trace(field,value):
    rows=trace(); rows[500][field]=value
    with pytest.raises(ValueError): contact_summary(rows)


@pytest.mark.parametrize('mode',MODES)
def test_native_smoke(tmp_path,mode):
    mj=pytest.importorskip('mujoco')
    dest=tmp_path/'contact.xml'; build_contact_model(Path('models/modular_dual.xml'),dest)
    model=mj.MjModel.from_xml_path(str(dest)); rows=run_trial(mj,model,mode=mode)
    assert (model.nq,model.nv,model.nu)==(24,23,16)
    assert contact_summary(rows)['samples']==TOTAL
