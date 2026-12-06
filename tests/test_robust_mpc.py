import numpy as np
import pytest
from surgiguard.robust_mpc import solve_budgeted, observed_rollout, BudgetExpired, experiment, metrics, THRESHOLD
from surgiguard.predictive_dual import HOME_PAIR, desired_at
from surgiguard.deadline_dual import retreat_reference


def template():
    return np.stack([desired_at(1.,"offset"),desired_at(1.06,"offset")])


def test_desired_feasible_uses_one_rollout():
    pytest.importorskip("scipy")
    t = template()
    p,g,u,n,s,i,r = solve_budgeted(lambda q:np.array([THRESHOLD+.01]),t,None,1.,clock=lambda:0.)
    np.testing.assert_allclose(p,t)
    assert not u and n==1 and not r


def test_incomplete_forecast_retains_completed_feasible_plan():
    pytest.importorskip("scipy")
    t = template()
    calls = []
    def evaluate(q):
        calls.append(q.copy())
        if len(calls)==1:
            return np.array([THRESHOLD-.01])
        if len(calls)==2:
            return np.array([THRESHOLD+.01])
        raise BudgetExpired
    p,g,u,n,s,i,r = solve_budgeted(evaluate,t,None,1.,clock=lambda:0.)
    np.testing.assert_allclose(p,calls[1])
    assert not u and n==2 and i and r


def test_no_completed_forecast_explicitly_unresolved():
    pytest.importorskip("scipy")
    p,g,u,n,s,i,r = solve_budgeted(lambda q:np.array([1.]),template(),None,0.,clock=lambda:0.)
    assert u and i and r and n==0
    np.testing.assert_allclose(p,np.tile(retreat_reference(),(2,1)))


def test_native_observation_rollout_and_reserve():
    pytest.importorskip("mujoco")
    from surgiguard.dynamic_dual import setup,obstacle_at
    from surgiguard.optimized_dual import Geometry
    mj,m,groups,obs = setup()
    scratch = mj.MjData(m)
    geo = Geometry(mj,m,groups,obs)
    est = (HOME_PAIR.copy(),np.zeros(14),obstacle_at(0.,"offset"),np.zeros(3),.04)
    plan = np.tile(HOME_PAIR,(2,1))
    a = observed_rollout(mj,m,scratch,geo,est,plan,0.,False,1.,clock=lambda:0.,stage_steps=10)
    b = observed_rollout(mj,m,scratch,geo,est,plan,0.,True,1.,clock=lambda:0.,stage_steps=10)
    assert a.shape==(6,) and np.all(b<a)
    with pytest.raises(BudgetExpired):
        observed_rollout(mj,m,scratch,geo,est,plan,0.,True,0.,clock=lambda:0.)


def test_native_short_experiment():
    pytest.importorskip("scipy")
    pytest.importorskip("mujoco")
    stats = []
    rows = experiment(duration=.04,stats=stats)
    assert rows.shape==(2,20,56) and np.isfinite(rows).all()
    assert stats[1].shape==(2,8)
    summary = metrics(rows,stats)
    assert 0<=summary["reserve_budgeted_mpc"]["within_yaw_and_insertion_tolerance_fraction"]<=1
