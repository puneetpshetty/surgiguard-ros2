import numpy as np
import pytest

from surgiguard.continuous_mpc import (
    AXES, LOW, HIGH, encode, decode, cost, solve_continuous, rollout, experiment,
    THRESHOLD,
)
from surgiguard.predictive_dual import HOME_PAIR, desired_at


def test_plan_parameterization_preserves_other_axes():
    template = np.stack([desired_at(1.,"offset"),desired_at(1.1,"offset")])
    np.testing.assert_allclose(decode(encode(template),template),template)
    z = np.linspace(0,1,8)
    p = decode(z,template)
    assert np.all(p[:,AXES]>=LOW) and np.all(p[:,AXES]<=HIGH)
    np.testing.assert_allclose(np.delete(p,AXES,axis=1),np.delete(template,AXES,axis=1))
    assert cost(z,z)==0


def test_continuous_optimization_reaches_non_grid_feasible_solution():
    pytest.importorskip("scipy")
    template = np.tile(HOME_PAIR,(2,1))
    template[:,0] = .6
    def evaluate(plan):
        return np.array([THRESHOLD+.137-plan[0,0], THRESHOLD+.137-plan[1,0]])
    plan,gap,unresolved,n,status,obj = solve_continuous(evaluate,template,max_eval=100,max_iter=12)
    assert not unresolved and gap>=THRESHOLD
    assert n<=100
    np.testing.assert_allclose(plan[:,0],.137,atol=.025)
    assert obj<cost(encode(np.tile(HOME_PAIR,(2,1))),encode(template))+.6


def test_infeasible_and_evaluation_cap():
    pytest.importorskip("scipy")
    template = np.tile(HOME_PAIR,(2,1))
    plan,gap,unresolved,n,status,obj = solve_continuous(lambda p:np.array([-.01]),template,max_eval=3)
    assert unresolved and gap<THRESHOLD and n<=3 and np.isfinite(plan).all()


def test_native_rollout_finite_and_isolated():
    pytest.importorskip("mujoco")
    from surgiguard.dynamic_dual import setup,move_obstacle
    from surgiguard.dual_articulated import home
    from surgiguard.optimized_dual import Geometry
    mj,m,groups,obs = setup()
    d = home(mj,m)
    move_obstacle(d,0.,"offset")
    mj.mj_forward(m,d)
    scratch = mj.MjData(m)
    geo = Geometry(mj,m,groups,obs)
    q = d.qpos.copy()
    bounds = rollout(mj,m,d,scratch,geo,np.tile(q,(2,1)),"offset",stage_steps=10)
    assert bounds.shape==(6,) and np.isfinite(bounds).all()
    np.testing.assert_array_equal(d.qpos,q)
    assert d.time==0


def test_native_short_paired_experiment():
    pytest.importorskip("scipy")
    pytest.importorskip("mujoco")
    stats = []
    rows = experiment(duration=.04,stats=stats)
    assert rows.shape==(2,20,56) and np.isfinite(rows).all()
    assert stats[1].shape==(2,6) and np.all(stats[1][:,1]<=40)
