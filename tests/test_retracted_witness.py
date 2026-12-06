import numpy as np
import pytest
from surgiguard.retracted_witness import reference,witness
from surgiguard.final_goal_validation import scenario,N_PAIRS
from surgiguard.goal_detour import fixture
from surgiguard.window_validation import scenario as prior

def test_reference_keeps_goal_and_retracts_before_wait():
    for name in ("left_tool","right_tool"):
        arm,start,goal,_=fixture(name)
        q,t=reference(name)
        np.testing.assert_allclose(q[0],start)
        np.testing.assert_allclose(q[-1],goal)
        assert q[1,arm+2]==.055 and t[1]==1.5 and t[2]==6.5
        np.testing.assert_allclose(q[1],q[2])
        assert t[-1]<16.

def test_new_registered_seeds():
    cases=[scenario(i) for i in range(N_PAIRS)]
    assert len({s.seed for s in cases})==24
    assert sum(s.cohort=="dropout" for s in cases)==12
    assert not ({s.seed for s in cases}&{prior(i).seed for i in range(24)})

def test_native_witness_reports_actual_bound():
    pytest.importorskip("mujoco")
    for i in (0,1):
        r=witness(scenario(i))
        assert r["finishes"] and np.isfinite(r["minimum_bound_mm"])
        assert r["minimum_bound_mm"]<=r["minimum_sample_mm"]+1e-8
        assert r["pass"]==(r["minimum_bound_mm"]>=10.)
