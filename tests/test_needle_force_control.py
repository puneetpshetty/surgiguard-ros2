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


def test_disturbance_protocol_and_metrics():
    import numpy as np
    from surgiguard.needle_force_control import disturbance_load, disturbance_metrics
    assert [disturbance_load(k) for k in (1999,2000,2249,2250)]==[0,-.12,-.12,0]
    a=np.zeros((4500,5)); a[:,2]=.08; a[2000:2300,2]=0
    metrics=disturbance_metrics(a,.002)
    assert metrics["pulse_min_N"]==0
    assert metrics["post_pulse_contact_latency_s"]==pytest.approx(.102)
    assert metrics["post_pulse_band_entry_s"]==pytest.approx(.102)
    a[2250:,2]=0
    assert disturbance_metrics(a,.002)["post_pulse_band_entry_s"] is None

def test_native_disturbance_bounded(tmp_path):
    pytest.importorskip("mujoco")
    import numpy as np
    from surgiguard.needle_mount import contact_model
    from surgiguard.needle_force_control import run
    mj,m=contact_model(tmp_path/"model.xml")
    a=run(mj,m,disturbance=True)
    assert a.shape==(4500,5)
    assert np.isfinite(a).all()
    assert np.all(a[250:,1]==.08)
    assert np.max(np.abs(a[:,3]))<=.004
    assert np.max(np.abs(np.diff(a[:,3])))<=.008*m.opt.timestep+1e-12
    assert np.all(a[:,2]>=0)
    with pytest.raises(ValueError): run(mj,m,recovery=True,disturbance=True)


def test_haptic_replay_on_native_disturbance(tmp_path):
    pytest.importorskip("mujoco")
    import numpy as np
    from surgiguard.needle_mount import contact_model
    from surgiguard.needle_force_control import run
    from surgiguard.haptic_cue import trace_cue
    mj,m=contact_model(tmp_path/"model.xml")
    a=run(mj,m,disturbance=True)
    cue=np.asarray(trace_cue(a[:,2],m.opt.timestep))
    assert cue.shape==(4500,)
    assert np.isfinite(cue).all()
    assert np.all((-0.12<=cue)&(cue<=0))
    assert np.min(cue)<0
    assert np.max(np.abs(np.diff(np.r_[0.,cue])))<=.6*m.opt.timestep+1e-12


def test_matched_trace_metrics():
    import numpy as np
    from surgiguard.needle_force_control import matched_trace_metrics
    a = np.zeros((4500, 5))
    a[:, 0] = .002*np.arange(1, 4501)
    a[250:, 1:3] = .08
    b = a.copy()
    assert all(v == 0 for v in matched_trace_metrics(a, b, .002).values())
    b[2000:2250, 2] += .04
    m = matched_trace_metrics(a, b, .002)
    assert m["pulse_force_delta_rmse_N"] == pytest.approx(.04)
    assert m["post_force_delta_rmse_N"] == 0
    assert 0 < m["pulse_cue_delta_rmse_N"] <= .04 + 1e-12
    assert m["post_cue_delta_rmse_N"] > 0
    b[1999, 2] += .01
    with pytest.raises(ValueError): matched_trace_metrics(a, b, .002)
    with pytest.raises(ValueError): matched_trace_metrics(a, a, .004)
    with pytest.raises(ValueError): matched_trace_metrics(a[:-1], a, .002)
