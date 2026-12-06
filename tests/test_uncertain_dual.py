import numpy as np
import pytest

from surgiguard.uncertain_dual import observation,noise_stream,reserve,forecast,experiment,summarize,Q_NOISE,V_NOISE,OBS_NOISE
from surgiguard.predictive_dual import HOME_PAIR
from surgiguard.dynamic_dual import setup
from surgiguard.dual_articulated import home


def test_delayed_observation_extrapolates_linear_fixture():
    dt = .002
    v = np.full(14,.1)
    pv = np.array([.05,-.03,.02])
    history = [(HOME_PAIR+k*dt*v,v,k*dt*pv) for k in range(61)]
    q,vhat,pos,vel,age = observation(history,dt,np.full(14,-2.),np.full(14,2.))
    np.testing.assert_allclose(q,HOME_PAIR+.12*v)
    np.testing.assert_allclose(vhat,v)
    np.testing.assert_allclose(pos,.12*pv)
    np.testing.assert_allclose(vel,pv)
    assert age==pytest.approx(.04)


def test_noise_deterministic_and_bounded():
    a = noise_stream(21,100)
    b = noise_stream(21,100)
    for x,y,limit in zip(a,b,(Q_NOISE,V_NOISE,OBS_NOISE)):
        np.testing.assert_array_equal(x,y)
        assert np.all(np.abs(x)<=limit)
    assert reserve(.04,.2)>reserve(.04,0)>reserve(0,0)
    with pytest.raises(ValueError):
        reserve(-1.,0.)


def test_native_forecast_uses_only_observed_state():
    pytest.importorskip("mujoco")
    mj,m,groups,obstacle = setup()
    d = home(mj,m)
    scratch = mj.MjData(m)
    estimate = (d.qpos.copy(),d.qvel.copy(),np.array([-.035,.09,.145]),np.zeros(3),.04)
    plain = forecast(mj,m,scratch,groups,obstacle,estimate,HOME_PAIR,0.,False,steps=10)
    robust = forecast(mj,m,scratch,groups,obstacle,estimate,HOME_PAIR,0.,True,steps=10)
    assert robust<plain
    assert d.time==0


def test_native_short_paired_telemetry():
    pytest.importorskip("mujoco")
    x = experiment(duration=.10)
    assert x.shape==(2,50,54)
    np.testing.assert_allclose(x[0,:,12:26],x[1,:,12:26],atol=1e-10)
    assert np.all(x[:,:,11]<=.04+1e-10)
    assert summarize(x)["reserve_observer"]["samples"]==50
