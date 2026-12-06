import pytest
from surgiguard.needle_force_control import advance

def test_feedback_direction_and_bounds():
    assert advance(0,0,.08,.002)>0
    assert advance(0,.2,.08,.002)<0
    assert advance(.004,0,.08,.002)==.004
    assert advance(-.004,.2,.08,.002)==-.004
    assert advance(0,0,100,.002)<=.008*.002

def test_invalid():
    for args in [(0,-1,1,.002),(0,0,1,0),(0,float("nan"),1,.002),(.005,0,1,.002)]:
        with pytest.raises(ValueError): advance(*args)

def test_native_bounded(tmp_path):
    pytest.importorskip("mujoco")
    from surgiguard.needle_mount import contact_model
    from surgiguard.needle_force_control import run
    import numpy as np
    mj,m=contact_model(tmp_path/"model.xml")
    a=run(mj,m)
    assert a.shape==(2000,5)
    assert np.isfinite(a).all()
    assert np.max(np.abs(a[:,3]))<=.004
    assert np.all(a[:,2]>=0)
