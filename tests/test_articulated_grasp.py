import math
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
import pytest

from surgiguard.articulated_grasp import (TOTAL, MODES, build_model, phase_command,
                                        relative_position, run, summarize)

BASE='<mujoco><worldbody><body name="a_wrist_yaw_frame"><geom name="a_jaw_right_pad" contype="1" conaffinity="2"/><geom name="a_jaw_left_pad" contype="1" conaffinity="2"/></body></worldbody><keyframe><key name="home"/></keyframe></mujoco>'


def test_derived_model(tmp_path):
    source=tmp_path/'base.xml'; source.write_text(BASE)
    out=tmp_path/'derived.xml'; build_model(source,out)
    root=ET.parse(out).getroot()
    assert source.read_text()==BASE and root.find('keyframe') is None
    assert root.find('equality') is None
    assert root.find("worldbody/body[@name='free_needle']/freejoint").get('name')=='needle_free'
    assert root.find(".//geom[@name='free_needle_geom']").get('contype')=='8'
    for name in ('a_jaw_right_pad','a_jaw_left_pad'):
        pad=root.find(f".//geom[@name='{name}']")
        assert pad.get('contype')=='9' and pad.get('conaffinity')=='10'
    with pytest.raises(ValueError): build_model(source,out)
    with pytest.raises(ValueError): build_model(source,source)


@pytest.mark.parametrize('base',['<mujoco/>','<mujoco><worldbody/></mujoco>',BASE.replace('</mujoco>','<equality/></mujoco>')])
def test_bad_base(tmp_path,base):
    source=tmp_path/'base.xml'; source.write_text(base)
    with pytest.raises(ValueError): build_model(source,tmp_path/'out.xml')


@pytest.mark.parametrize('mode',MODES)
def test_command_sequence(mode):
    cmds=[phase_command(i,mode) for i in range(TOTAL)]
    assert len(cmds)==1100
    assert [sum(c[0]==phase for c in cmds) for phase in ('closure','carry','load','release')]==[250,500,100,250]
    assert all(c[1]==0 for c in cmds[:250])
    assert cmds[749][1]==pytest.approx(.008) and cmds[-1][1]==0
    assert all(c[3]==.005 for c in cmds[750:850]) and sum(c[3]!=0 for c in cmds)==100
    assert cmds[249][2]==(0 if mode=='closed' else .3) and cmds[-1][2]==.3
    assert all(a[1]<=b[1] for a,b in zip(cmds[250:749],cmds[251:750]))


@pytest.mark.parametrize('k,mode',[(-1,'open'),(TOTAL,'open'),(True,'open'),(1,'bad')])
def test_invalid_command(k,mode):
    with pytest.raises(ValueError): phase_command(k,mode)


def test_relative_pose():
    r=np.array([[0,-1,0],[1,0,0],[0,0,1]])
    assert np.allclose(relative_position([1,3,3],[1,2,3],r),[1,0,0])


@pytest.mark.parametrize('rotation',[np.zeros((3,3)),np.diag([1,1,-1]),np.full((3,3),float('nan'))])
def test_invalid_pose(rotation):
    with pytest.raises(ValueError): relative_position([0,0,0],[0,0,0],rotation)


def trace():
    return [dict(phase=phase_command(i,'closed')[0],time_s=(i+1)*.002,slip_m=.001,
                 needle_z_m=i*.00001,wrist_z_m=i*.00002,left_N=.05,right_N=.05) for i in range(TOTAL)]


def test_metrics():
    r=summarize(trace())
    assert r['samples']==1100 and r['closure_bilateral']
    assert r['carry_bilateral_fraction']==r['load_bilateral_fraction']==1
    assert r['needle_carry_m']==pytest.approx(.005) and r['wrist_carry_m']==pytest.approx(.01)
    assert r['release_final_contact_N']==.1


@pytest.mark.parametrize('field,value',[('time_s',0),('phase','bad'),('slip_m',-1),('left_N',float('nan'))])
def test_invalid_trace(field,value):
    rows=trace(); rows[500][field]=value
    with pytest.raises(ValueError): summarize(rows)


def test_incomplete():
    with pytest.raises(ValueError): summarize(trace()[:-1])


@pytest.mark.parametrize('mode',MODES)
def test_native_transport(tmp_path,mode):
    mj=pytest.importorskip('mujoco')
    dest=tmp_path/'derived.xml'; build_model(Path('models/modular_dual.xml'),dest)
    m=mj.MjModel.from_xml_path(str(dest)); rows=run(mj,m,mode=mode)
    assert (m.nq,m.nv,m.nu)==(23,22,16)
    result=summarize(rows)
    assert result['samples']==TOTAL and math.isfinite(result['needle_carry_m'])
