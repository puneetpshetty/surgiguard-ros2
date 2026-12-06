import numpy as np
import pytest
from surgiguard.risk_fallback import action_options,rank_fallback,BudgetExpired
from surgiguard.predictive_dual import HOME_PAIR

def options():
    lo=np.array([-1.,-.7,.04,-.8,-.8,0.,0.]*2)
    hi=np.array([1.,.7,.16,.8,.8,.65,.65]*2)
    return list(action_options(HOME_PAIR,np.zeros(14),lo,hi))

def test_bounded_candidates():
    opts=options()
    assert opts[0][0]==0
    np.testing.assert_allclose(opts[0][1],np.tile(HOME_PAIR,(2,1)))
    for _,p in opts:
        assert p.shape==(2,14)
        assert np.max(np.abs(p[:,[2,9]]-HOME_PAIR[[2,9]]))<=.01200001
        assert np.all(p[:,[2,9]]>=.04)
    assert len(opts)>3

def test_future_clearance_breaks_initial_bottleneck_tie():
    opts=options()[:2]
    def evaluate(p):
        future=.02 if np.array_equal(p,opts[1][1]) else .01
        return np.array([-.01,.02,.03,future,future,future])
    plan,gap,n,interrupt,i=rank_fallback(opts,evaluate,1.,clock=lambda:0.)
    assert i==opts[1][0] and gap==-.01 and n==2
    np.testing.assert_array_equal(plan,opts[1][1])

def test_incomplete_prediction_retains_incumbent():
    opts=options()
    def evaluate(p):
        if np.array_equal(p,opts[0][1]): return np.full(9,.01)
        raise BudgetExpired
    plan,gap,n,interrupt,i=rank_fallback(opts,evaluate,1.,clock=lambda:0.)
    assert i==0 and n==1 and interrupt
    np.testing.assert_array_equal(plan,opts[0][1])

def test_expired_budget_unverified_hold():
    opts=options()
    plan,gap,n,interrupt,i=rank_fallback(opts,lambda p:np.ones(9),0.,clock=lambda:0.)
    assert i==0 and n==0 and gap==-1. and interrupt

def test_native_stale_actions_marked_unresolved():
    pytest.importorskip("mujoco")
    from types import SimpleNamespace
    from surgiguard.challenge_dual import experiment,centers_at
    scenario=SimpleNamespace(damping=1.2,actuator=.9,lag=.04,noise=0.,
        centers=lambda t:centers_at(t,"dual_crossing"),available=lambda t:False,
        desired=lambda t:HOME_PAIR.copy())
    stats=[]
    x=experiment(duration=.18,scenario=scenario,stats=stats,policies=("retreat","risk"))
    assert x.shape==(2,90,64) and np.isfinite(x).all()
    mask=x[1,:,7]<=-10
    assert mask.any() and np.all(x[1,mask,9]==1)
    assert stats[1][:,1].max()<=8
