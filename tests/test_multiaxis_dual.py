import numpy as np
import pytest

from surgiguard.multiaxis_dual import expanded_candidates,tracking_cost,experiment,summarize,INSERTION_MIN
from surgiguard.predictive_dual import desired_at,HOME_PAIR,candidates


def test_expanded_candidate_order_bounds_and_uniqueness():
    q = desired_at(2.,"offset")
    original = q.copy()
    options = list(expanded_candidates(q))
    assert len(options)>20
    assert len({tuple(r) for _,r in options})==len(options)
    np.testing.assert_allclose(options[0][1],q)
    np.testing.assert_array_equal(q,original)
    np.testing.assert_allclose(options[-1][1],HOME_PAIR)
    costs = [tracking_cost(r,q) for _,r in options[:-1]]
    assert np.all(np.diff(costs)>=-1e-12)
    for _,r in options:
        assert np.all(r[[2,9]]>=INSERTION_MIN)
        assert np.all(r[[2,9]]<=.16)
        assert np.all(np.abs(r[[0,7]])<=1.)
    assert all(any(np.array_equal(a,b) for _,b in options) for _,a in candidates(q))


def test_obstacle_side_retraction_and_independent_yaw():
    q = desired_at(2.,"offset")
    for fixture,risk,other in (("crossing",0,7),("offset",7,0)):
        opts = [r for _,r in expanded_candidates(q,fixture)]
        assert any(r[risk+2]<q[risk+2] and r[other+2]==q[other+2] for r in opts)
        assert any(r[risk]==0 and r[other]==q[other] for r in opts)
    with pytest.raises(ValueError):
        list(expanded_candidates(q,"bad"))


def test_native_short_matched_experiment():
    pytest.importorskip("mujoco")
    x = experiment(duration=.06)
    assert x.shape==(2,30,56)
    np.testing.assert_allclose(x[0,:,11:28],x[1,:,11:28],atol=1e-10)
    assert np.isfinite(x).all()
    r = summarize(x)
    assert r["yaw_only"]["samples"]==r["multi_axis"]["samples"]==30
