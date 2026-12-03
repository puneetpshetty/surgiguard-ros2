import numpy as np
import pytest
from pathlib import Path
from surgiguard.brake_calibration import predicted_travel,trial

def test_prediction():
    assert predicted_travel(-.6,.02,4)==pytest.approx(.057)

@pytest.mark.parametrize("args",[(1,-1,1),(1,0,0),(float("nan"),0,1)])
def test_invalid(args):
    with pytest.raises(ValueError): predicted_travel(*args)

@pytest.mark.parametrize("axis,speed",[(0,.6),(1,-.6),(2,.02)])
def test_native(axis,speed):
    pytest.importorskip("mujoco")
    x,r=trial(Path("models/gimbal.xml").read_text(),axis,speed,.02,(0.,0.,.105))
    assert np.isfinite(x).all()
    assert x.shape[1]==8 and r["realized"]>=0
    assert r["exceeds"]==(r["realized"]>r["predicted"]+1e-9)
