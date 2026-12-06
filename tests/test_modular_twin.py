import numpy as np
import pytest
from surgiguard.modular_twin import setup,export_urdf,parity,experiment,NAMES

def test_native_layout_and_urdf(tmp_path):
    pytest.importorskip("mujoco");pytest.importorskip("scipy")
    mj,m=setup();p=tmp_path/"model.urdf";export_urdf(mj,m,p)
    import xml.etree.ElementTree as ET
    root=ET.parse(p).getroot()
    names={j.attrib["name"] for j in root.findall("joint") if j.attrib["type"]!="fixed"}
    assert names==set(NAMES)
    assert len(root.findall("link"))>16
    result=parity(mj,m,p,32)
    assert result["max_site_position_error_m"]<1e-8
    assert result["max_rotation_matrix_error"]<1e-8

def test_native_dynamics():
    pytest.importorskip("mujoco")
    mj,m=setup();x=experiment(mj,m)
    assert x.shape==(2000,66) and np.isfinite(x).all()
    assert np.ptp(x[:,20])>.5 and np.ptp(x[:,28])>.5
    assert np.all(np.abs(x[:,49:65])<=np.max(np.abs(m.actuator_ctrlrange),axis=1)+1e-8)
