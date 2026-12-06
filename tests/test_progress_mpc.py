import numpy as np
import pytest
from surgiguard.progress_mpc import solve_progress, experiment, metrics, THRESHOLD, BudgetExpired
from surgiguard.predictive_dual import desired_at
from surgiguard.deadline_dual import retreat_reference

def template():
    return np.stack([desired_at(1.,"offset"),desired_at(1.06,"offset")])

def test_desired_feasible():
    t = template()
    p,g,u,n,s,i,r = solve_progress(lambda p:np.array([THRESHOLD+.01]),t,None,1.,clock=lambda:0.)
    np.testing.assert_allclose(p,t)
    assert not u and not r and n==1

def test_completed_warm_retained_when_next_rollout_interrupts():
    t = template()
    warm = t.copy()
    warm[:,0] *= .5
    calls = []
    def evaluate(p):
        calls.append(p.copy())
        if len(calls)==1:
            return np.array([THRESHOLD+.01])
        raise BudgetExpired
    p,g,u,n,s,i,r = solve_progress(evaluate,t,warm,1.,clock=lambda:0.)
    np.testing.assert_allclose(p,warm)
    assert not u and i and n==1

def test_no_completed_rollout():
    p,g,u,n,s,i,r = solve_progress(lambda p:np.array([1.]),template(),None,0.,clock=lambda:0.)
    assert u and r and i and n==0
    np.testing.assert_allclose(p,np.tile(retreat_reference(),(2,1)))

def test_progress_search_retracts_only_as_needed():
    t = template()
    def evaluate(p):
        return np.array([THRESHOLD+.08-p[:,2].max()])
    p,g,u,n,s,i,r = solve_progress(evaluate,t,None,1.,clock=lambda:0.)
    assert not u and g>=THRESHOLD and n<=8
    assert np.all(p[:,2]>=.045)

def test_native_short():
    pytest.importorskip("mujoco")
    pytest.importorskip("scipy")
    stats = []
    x = experiment(duration=.04,stats=stats)
    assert x.shape==(2,20,56) and np.isfinite(x).all()
    assert stats[1].shape==(2,8)
    assert 0<=metrics(x,stats)["progress_search"]["within_yaw_and_insertion_tolerance_fraction"]<=1
