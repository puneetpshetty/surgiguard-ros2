from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import pytest
from surgiguard.native_dual import build_xml,run
SOURCE=(Path(__file__).resolve().parents[1]/"models/gimbal.xml").read_text()

def test_masks():
    root=ET.fromstring(build_xml(SOURCE))
    assert len(root.findall(".//joint[@name]"))==6
    assert len(root.findall(".//motor"))==6
    for i in range(2):
        for name in ("shaft","tip_geom"):
            g=root.find(f".//geom[@name='a{i}_{name}']")
            assert int(g.get("contype"))==1<<i
            assert int(g.get("conaffinity"))==1<<(1-i)

def test_invalid_gap():
    with pytest.raises(ValueError):build_xml(SOURCE,0)

def test_native():
    pytest.importorskip("mujoco")
    a=run(SOURCE,"baseline",.07);b=run(SOURCE,"staggered",.07)
    assert a.shape==b.shape==(2000,10)
    assert np.isfinite(a).all() and np.isfinite(b).all()
    assert a[:,2].max()>0
    assert b[:,2].max()<a[:,2].max()
