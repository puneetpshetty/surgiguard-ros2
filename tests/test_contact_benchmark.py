from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import pytest
from surgiguard.contact_benchmark import CASES, TIP_RADIUS, MARGIN, insertion_cap, requested, contact_xml, run, summarize

@pytest.mark.parametrize('center,radius',CASES)
def test_cap(center,radius):
    assert center-radius-TIP_RADIUS-insertion_cap(center,radius)==pytest.approx(MARGIN)

@pytest.mark.parametrize('center,radius',[(.1,.01),(.145,-1),(float('nan'),.01)])
def test_invalid(center,radius):
    with pytest.raises(ValueError):insertion_cap(center,radius)

def test_reference():
    assert requested(0)==pytest.approx(.105)
    assert requested(1)==pytest.approx(.155)
    assert requested(4)==pytest.approx(.105)
    assert np.all(np.diff([requested(t) for t in np.linspace(0,1,21)])>=0)

def test_xml_isolated_contact():
    source='<mujoco><worldbody><body name="slider"><geom type="sphere" size="0.004"/><geom type="capsule" contype="0"/></body></worldbody></mujoco>'
    root=ET.fromstring(contact_xml(source,*CASES[1]));assert root.find(".//geom[@name='contact_tip']").get('contype')=='1'
    assert root.find(".//geom[@name='contact_obstacle']").get('type')=='sphere'
    assert root.find(".//geom[@type='capsule']").get('contype')=='0'

def test_native_comparison():
    pytest.importorskip('mujoco')
    source=(Path(__file__).resolve().parents[1]/'models'/'gimbal.xml').read_text()
    a=summarize(run(source,*CASES[1],'baseline'));b=summarize(run(source,*CASES[1],'guarded'))
    assert a['peak_normal_force_N']>0.01
    assert b['peak_normal_force_N']<1e-6 and b['minimum_clearance_mm']>0
    assert b['guard_steps']>0
