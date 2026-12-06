import numpy as np
import pytest
from surgiguard.challenge_dual import centers_at, available, estimate_at, setup, MultiGeometry, forecast, experiment, metrics, recovery_time, BudgetExpired
from surgiguard.predictive_dual import HOME_PAIR

def test_fixture_motion_and_dropout():
    assert centers_at(0.,"dual_crossing").shape==(2,3)
    assert not available(1.5,"unexpected_dropout")
    assert available(1.8,"unexpected_dropout")
    assert not np.allclose(centers_at(1.65,"unexpected_dropout"),centers_at(1.65,"dual_crossing"))
    np.testing.assert_allclose(centers_at(0.,"initial_overlap")[0],[-.09,0,.08])

def test_estimator_uses_acquisition_time_and_no_future_measurements():
    p = np.zeros((2,3))
    q = HOME_PAIR.copy()
    v = np.zeros(14)
    history = [(0.,q,v,p),(.04,q,v,p+.04),(.12,q,v,p+100.)]
    est = estimate_at(history,.14,np.full(14,-2.),np.full(14,2.))
    assert est[4]==pytest.approx(.10)
    np.testing.assert_allclose(est[3],np.ones((2,3)))
    np.testing.assert_allclose(est[2],p+.14)

def test_sustained_clearance_metric():
    rows = np.zeros((80,64))
    rows[:,0] = np.arange(1,81)*.002
    rows[:,5:7] = .02
    rows[:10,3] = 1
    assert recovery_time(rows,.002)==pytest.approx(.022)
    assert recovery_time(rows[:20],.002) is None

def test_native_two_obstacles_and_interrupted_forecast():
    pytest.importorskip("mujoco")
    from surgiguard.dual_articulated import home
    mj,m,groups,obs = setup()
    geo = MultiGeometry(mj,m,groups,obs)
    d = home(mj,m)
    d.mocap_pos[:] = centers_at(0.,"dual_crossing")
    mj.mj_forward(m,d)
    assert geo.gaps(d).shape==(3,)
    est = (d.qpos.copy(),d.qvel.copy(),d.mocap_pos.copy(),np.zeros((2,3)),.04)
    plan = np.tile(HOME_PAIR,(2,1))
    bounds = forecast(mj,m,mj.MjData(m),geo,est,plan,0.,1.,True,clock=lambda:0.,stage_steps=10)
    assert bounds.shape==(9,) and np.isfinite(bounds).all()
    with pytest.raises(BudgetExpired):
        forecast(mj,m,mj.MjData(m),geo,est,plan,0.,0.,True,clock=lambda:0.)

def test_native_short_paired_telemetry():
    pytest.importorskip("mujoco")
    stats=[]
    x=experiment(duration=.04,stats=stats)
    assert x.shape==(2,20,64) and np.isfinite(x).all()
    assert stats[1].shape==(2,8)
    assert metrics(x,stats)["stale_aware"]["samples"]==20
