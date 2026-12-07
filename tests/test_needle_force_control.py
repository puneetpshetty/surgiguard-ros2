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


def test_recovery_policy():
    from surgiguard.needle_force_control import recovery_step, recovery_target
    assert recovery_step(0,0,.08,.002)==pytest.approx(.000008)
    assert recovery_step(.004,0,.08,.002)==.004
    assert recovery_step(.001,.2,.08,.002)<.001
    assert recovery_step(.001,0,0,.002)<.001
    assert recovery_step(-.001,0,0,.002)>-.001
    assert recovery_step(.000001,0,0,.002)==0
    with pytest.raises(ValueError): recovery_step(0,float("nan"),0,.002)
    assert [recovery_target(k) for k in (0,250,1999,2000,2499,2500,4499)]==[0,.08,.08,0,0,.08,.08]

def test_native_recovery_bounded(tmp_path):
    pytest.importorskip("mujoco")
    from surgiguard.needle_mount import contact_model
    from surgiguard.needle_force_control import run
    import numpy as np
    mj,m=contact_model(tmp_path/"model.xml")
    a=run(mj,m,recovery=True)
    assert a.shape==(4500,5)
    assert np.isfinite(a).all()
    assert np.max(np.abs(a[:,3]))<=.004
    assert np.max(np.abs(np.diff(a[:,3])))<=.008*m.opt.timestep+1e-12
    assert np.all(a[:,2]>=0)
    assert abs(a[2499,3])<abs(a[1999,3])
    assert np.max(a[2500:,3])>a[2499,3]
