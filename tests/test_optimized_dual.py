import numpy as np
import pytest
from surgiguard.optimized_dual import batch_extents, prune_allowed, select_fast, Geometry, fast_forecast, experiment, THRESHOLD
from surgiguard.dual_articulated import primitive_half_extent
from surgiguard.predictive_dual import HOME_PAIR,choose_candidate


def test_vector_extents_match_scalar_random_rotations():
    rng = np.random.default_rng(23)
    for _ in range(20):
        rotations = np.stack([np.linalg.qr(rng.normal(size=(3,3)))[0] for _ in range(3)])
        sizes = rng.uniform(.001,.1,(3,3))
        actual = batch_extents(sizes,rotations,[0,1,2])
        expected = np.array([primitive_half_extent(k,s,r) for k,s,r in zip(("box","capsule","cylinder"),sizes,rotations)])
        np.testing.assert_allclose(actual,expected,atol=1e-14)
    with pytest.raises(ValueError):
        batch_extents(sizes,rotations,[0,1,3])


def test_pruning_preserves_feasible_and_first_best_tie():
    opts = [(i, np.array([i])) for i in range(4)]
    for scores in ([-.01,-.02,-.01,-.03],[-.01,-.02,.03,.04]):
        def evaluate(q,b):
            score = scores[int(q[0])]
            return score,1,prune_allowed(score,b)
        fast,work = select_fast(iter(opts),evaluate)
        slow = choose_candidate(((i,q,scores[i]) for i,q in opts),THRESHOLD)
        assert fast[0]==slow[0] and fast[2:]==slow[2:]
        assert work[1]>0
    assert not prune_allowed(.02,.03)


def test_native_geometry_and_forecast_match():
    pytest.importorskip("mujoco")
    from surgiguard.dynamic_dual import setup,gaps,forecast,move_obstacle
    from surgiguard.dual_articulated import home
    mj,m,groups,obs = setup()
    d = home(mj,m)
    move_obstacle(d,0.,"offset")
    mj.mj_forward(m,d)
    geo = Geometry(mj,m,groups,obs)
    np.testing.assert_allclose(geo.gaps(d),gaps(mj,m,d,groups,obs),atol=1e-12)
    scratch = mj.MjData(m)
    old = forecast(mj,m,d,scratch,groups,obs,HOME_PAIR,"offset",True,steps=20)
    new,steps,cut = fast_forecast(mj,m,d,scratch,geo,HOME_PAIR,"offset",steps=20)
    assert not cut and steps==20
    assert new==pytest.approx(old,abs=1e-12)


def test_native_short_paired_equivalence():
    pytest.importorskip("mujoco")
    stats = []
    rows = experiment(duration=.06,stats=stats)
    assert rows.shape==(2,30,56)
    np.testing.assert_allclose(rows[0,:,28:56],rows[1,:,28:56],atol=1e-9)
    assert len(stats)==2 and stats[1].shape==(3,5)
