import numpy as np
import pytest

from surgiguard.predictive_dual import (
    candidates, choose_candidate, predicted_gap, govern, desired_at, experiment, summarize,
    HOME_PAIR, MARGIN,
)


def test_candidate_scaling_preserves_non_yaw_coordinates():
    desired = desired_at(2., "symmetric")
    opts = list(candidates(desired))
    assert [s for s, _ in opts] == [1., .75, .5, .25, 0., -1.]
    for scale, q in opts[:-1]:
        np.testing.assert_allclose(q[[0, 7]], desired[[0, 7]]*scale)
        np.testing.assert_allclose(np.delete(q, [0, 7]), np.delete(desired, [0, 7]))
    np.testing.assert_allclose(opts[-1][1], HOME_PAIR)
    assert not np.shares_memory(opts[0][1], desired)


def test_selection_first_feasible_and_unresolved():
    q = HOME_PAIR.copy()
    assert choose_candidate([(1., q, .002), (.75, q, .02), (.5, q, .03)])[0] == .75
    scale, _, gap, unresolved = choose_candidate([(1., q, -.01), (.5, q, .003), (0., q, .002)])
    assert (scale, gap, unresolved) == (.5, .003, True)
    with pytest.raises(ValueError):
        choose_candidate([(1., q, float("nan"))])
    with pytest.raises(ValueError):
        choose_candidate([])


def test_native_prediction_isolated_and_finite():
    pytest.importorskip("mujoco")
    from surgiguard.dual_articulated import setup, home
    mj, m, groups = setup()
    live = home(mj, m)
    scratch = mj.MjData(m)
    state = (live.qpos.copy(), live.qvel.copy(), live.time, live.ctrl.copy())
    gap = predicted_gap(mj, m, live, scratch, groups, HOME_PAIR, steps=10)
    assert np.isfinite(gap) and gap > MARGIN
    np.testing.assert_array_equal(live.qpos, state[0])
    np.testing.assert_array_equal(live.qvel, state[1])
    np.testing.assert_array_equal(live.ctrl, state[3])
    assert live.time == state[2]
    scale, q, gap, unresolved = govern(mj, m, live, scratch, groups, HOME_PAIR)
    assert scale == 1 and not unresolved


def test_native_paired_short_motion_and_summary():
    pytest.importorskip("mujoco")
    x = experiment(duration=.12)
    assert x.shape == (2, 60, 49)
    assert np.isfinite(x).all()
    np.testing.assert_allclose(x[0, :, 7:21], x[1, :, 7:21], atol=1e-10)
    r = summarize(x)
    assert r["unassisted"]["samples"] == r["predictive"]["samples"] == 60
    assert r["unassisted"]["intervention_samples"] == 0
    assert 0 <= r["predictive"]["unresolved_samples"] <= 60
