import numpy as np
import pytest
from surgiguard.departure_gate import DepartureGate
from surgiguard.window_validation import scenario,N_PAIRS,SEED_BASE
from surgiguard.goal_validation import scenario as previous
from surgiguard.dynamic_goal import experiment

def observation(z,age=.04):
    return (np.zeros(14),np.zeros(14),np.array([[0.,0.,z],[1.,0.,0.]]),np.zeros((2,3)),age)

def test_requires_observed_excursion_and_return():
    g=DepartureGate()
    for t in np.arange(.04,1.,.02):assert not g.update(t,observation(.155))
    assert not g.update(1.,observation(.12))
    for t in np.arange(1.02,1.24,.02):assert not g.update(t,observation(.155))
    assert g.update(1.30,observation(.155))

def test_stale_or_duplicate_data_cannot_release():
    g=DepartureGate()
    g.update(.04,observation(.155))
    g.update(.2,observation(.12))
    g.update(.4,observation(.155))
    assert not g.update(.8,observation(.155,.4))
    assert not g.update(.8,observation(.155))
    assert not g.update(.8,observation(.155))
    assert g.opened_at is None

def test_fresh_seed_population():
    xs=[scenario(i) for i in range(N_PAIRS)]
    assert len({s.seed for s in xs})==24
    assert sum(s.cohort=="dropout" for s in xs)==12
    assert not ({s.seed for s in xs}&{previous(i).seed for i in range(32)})

def test_native_gated_start():
    pytest.importorskip("mujoco")
    sc=scenario(0);stats={}
    x=experiment(name=sc.name,seed=sc.seed,scenario=sc,duration=.08,stats=stats,departure_gate=True)
    assert x.shape==(2,40,56) and np.isfinite(x).all()
    assert stats["departure_gate_opened_at_s"] is None
    assert np.all(stats["decisions"][:,1]==0)
