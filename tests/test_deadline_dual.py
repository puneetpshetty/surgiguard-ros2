import numpy as np
import pytest
from surgiguard.deadline_dual import choose_budgeted, retreat_reference, experiment, MAX_STEPS
from surgiguard.predictive_dual import HOME_PAIR
from surgiguard.optimized_dual import THRESHOLD


def test_interrupted_candidate_never_selected():
    options = [(1.,HOME_PAIR.copy())]
    def evaluate(q,b,remaining):
        return (.03,100,"complete") if b is None else (.09,10,"interrupted")
    result,work = choose_budgeted(options,evaluate,1.,clock=lambda:0.)
    assert result[0]==-2 and not result[3]
    assert work[3] and work[4] and work[0]==110


def test_unverified_retreat_flag():
    result,work = choose_budgeted([],lambda q,b,n:(.1,0,"interrupted"),1.,clock=lambda:0.)
    assert result[0]==-3 and result[3] and work[3] and work[4]
    np.testing.assert_allclose(result[1],retreat_reference())


def test_budgeted_feasible_candidate_and_step_cap():
    def evaluate(q,b,n):
        return (.03,min(n,100),"complete")
    result,work = choose_budgeted([(1.,HOME_PAIR.copy())],evaluate,1.,clock=lambda:0.)
    assert result[0]==1 and not result[3]
    assert work[0]==200 and work[0]<=MAX_STEPS


def test_native_short_paired():
    pytest.importorskip("mujoco")
    stats = []
    rows = experiment(duration=.06,stats=stats)
    assert rows.shape==(2,30,56) and np.isfinite(rows).all()
    assert stats[1].shape==(3,7)
    assert np.all(stats[1][:,1]<=MAX_STEPS)
