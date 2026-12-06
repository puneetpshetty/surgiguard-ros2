import numpy as np
import pytest
from surgiguard.challenge_dual import local_hold_reference, experiment
from surgiguard.dropout_hold import analyze, MODES
from surgiguard.predictive_dual import HOME_PAIR


def test_local_hold_clamps_and_latches():
    lo,hi=np.full(14,-1.),np.full(14,1.)
    q=HOME_PAIR.copy()
    q[0]=1.2
    latched=local_hold_reference(q,lo,hi)
    assert latched[0]==1.
    new=local_hold_reference(np.zeros(14),lo,hi,latched)
    np.testing.assert_array_equal(new,latched)
    assert not np.shares_memory(new,latched)


def test_invalid_local_feedback():
    with pytest.raises(ValueError):
        local_hold_reference(np.full(14,np.nan),np.zeros(14),np.ones(14))
    with pytest.raises(ValueError):
        local_hold_reference(np.zeros(14),np.ones(14),np.zeros(14))


def test_native_short_stale_hold_latches_and_marks_unresolved():
    pytest.importorskip("mujoco")
    from types import SimpleNamespace
    from surgiguard.challenge_dual import centers_at
    scenario=SimpleNamespace(damping=1.2,actuator=.9,lag=.04,noise=0.,
        centers=lambda t:centers_at(t,"dual_crossing"),available=lambda t:False,
        desired=lambda t:HOME_PAIR.copy())
    stats=[]
    rows=experiment(duration=.22,scenario=scenario,stats=stats,policies=("retreat","hold"))
    assert rows.shape==(2,110,64)
    mask=rows[1,:,7]==-4
    assert mask.any() and np.all(rows[1,mask,9]==1)
    commands=rows[1,mask,28:42]
    np.testing.assert_allclose(commands,np.broadcast_to(commands[0],commands.shape))
    assert analyze(rows,stats,MODES)[MODES[1]]["hold_samples"]>0


def test_native_default_comparison_preserved():
    pytest.importorskip("mujoco")
    stats=[]
    rows=experiment(duration=.04,stats=stats)
    assert rows.shape==(2,20,64) and np.isfinite(rows).all()
    assert not np.any(rows[:,:,7]==-4)
