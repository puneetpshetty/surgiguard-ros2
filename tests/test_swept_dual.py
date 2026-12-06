import numpy as np
import pytest

from surgiguard.swept_dual import (
    relative_travel, interval_bound, asymmetric_candidates, disturbance,
    experiment, summarize, forecast_bound, RADIUS_M,
)
from surgiguard.predictive_dual import HOME_PAIR, desired_at


def test_relative_travel_and_interval_bound():
    q = HOME_PAIR.copy()
    b = q.copy()
    b[0] += .1
    b[9] += .02
    assert relative_travel(q,b) == pytest.approx(.1*RADIUS_M+.02)
    assert interval_bound(q,q,.03,.03) == pytest.approx(.03)
    assert interval_bound(q,b,.06,.06) == pytest.approx(.025)
    assert interval_bound(b,q,.06,.06) == pytest.approx(.025)
    with pytest.raises(ValueError):
        interval_bound(q,b,np.nan,.02)


def test_asymmetric_candidates_sorted_and_preserve_other_joints():
    q = desired_at(2.,"offset")
    opts = list(asymmetric_candidates(q))
    assert len(opts) == 26
    np.testing.assert_allclose(opts[0][1],q)
    np.testing.assert_allclose(opts[-1][1],HOME_PAIR)
    costs = [np.sum((r[[0,7]]-q[[0,7]])**2) for _,r in opts[:-1]]
    assert np.all(np.diff(costs)>=-1e-12)
    assert any(abs(r[0]) != abs(r[7]) for _,r in opts[:-1])
    for _,r in opts[:-1]:
        np.testing.assert_allclose(np.delete(r,[0,7]),np.delete(q,[0,7]))


def test_disturbance_is_bounded_and_fixture_specific():
    assert not np.any(disturbance(1.25,"nominal"))
    assert disturbance(1.25,"pulse")[0] == pytest.approx(.012)
    assert disturbance(1.85,"pulse")[10] == pytest.approx(-.006)
    assert not np.any(disturbance(3.,"pulse"))


def test_native_swept_forecast_isolated():
    pytest.importorskip("mujoco")
    from surgiguard.dual_articulated import setup,home
    mj,m,groups = setup()
    live = home(mj,m)
    scratch = mj.MjData(m)
    q = live.qpos.copy()
    b = forecast_bound(mj,m,live,scratch,groups,q,steps=10)
    assert b > .01
    np.testing.assert_array_equal(live.qpos,q)
    assert live.time == 0


def test_native_short_paired_telemetry():
    pytest.importorskip("mujoco")
    x = experiment(duration=.06)
    assert x.shape == (2,30,64)
    np.testing.assert_allclose(x[0,:,8:22],x[1,:,8:22],atol=1e-10)
    assert np.isfinite(x).all()
    assert summarize(x)["swept_asymmetric"]["samples"] == 30
