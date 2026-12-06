import numpy as np
import pytest
from surgiguard.goal_validation import scenario,witness,aggregate,N_PAIRS,SHARDS,SEED_BASE,DURATION
from surgiguard.dynamic_goal import experiment

def test_registered_population():
    cases=[scenario(i) for i in range(N_PAIRS)]
    assert len({s.seed for s in cases})==32
    assert sum(s.cohort=="dropout" for s in cases)==16
    assert sum(s.name=="left_tool" for s in cases)==16
    assert all(s.peak+s.halfwidth<6.5 for s in cases)
    assert scenario(2)==cases[2]

def test_witness_trajectory_independent_of_controller():
    sc=scenario(2)
    assert not sc.available(sc.dropout_start+.01)
    assert sc.available(6.5)
    assert sc.centers(sc.peak)[0,2]<sc.centers(0.)[0,2]
    np.testing.assert_allclose(sc.centers(6.5),sc.centers(0.))

def test_incomplete_aggregate(tmp_path):
    with pytest.raises(ValueError,match="incomplete"):
        aggregate(tmp_path,tmp_path/"out")

def test_native_witness_and_parameterized_short_run():
    pytest.importorskip("mujoco")
    sc=scenario(0)
    audit=witness(sc)
    assert audit["status"]=="audited" and audit["finishes"]
    assert np.isfinite(audit["minimum_bound_mm"])
    stats={}
    x=experiment(name=sc.name,seed=sc.seed,scenario=sc,duration=.08,stats=stats)
    assert x.shape==(2,40,56) and np.isfinite(x).all()
