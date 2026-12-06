import numpy as np
import pytest
from surgiguard.heldout_validation import scenario,wilson,N_PAIRS,SHARDS,reference_audit,trial,aggregate

def test_registered_population():
    xs=[scenario(i) for i in range(N_PAIRS)]
    assert len(set(x.seed for x in xs))==500
    assert sum(x.cohort=="nominal" for x in xs)==250
    assert sum(x.cohort=="adverse" for x in xs)==250
    assert scenario(33)==xs[33]
    assert len({i for s in range(SHARDS) for i in range(s,N_PAIRS,SHARDS)})==500

def test_nominal_and_adverse_parameters():
    a,b=scenario(0),scenario(1)
    assert a.dropout_duration==0 and b.dropout_duration>0
    assert a.available(1.5)
    assert not b.available(b.dropout_start+.01)
    assert a.centers(1.).shape==(2,3)
    assert a.desired(1.).shape==(14,)
    assert b.noise>0 and b.lag>=.04

def test_wilson_interval():
    lo,hi=wilson(0,250)
    assert lo==pytest.approx(0.) and .01<hi<.02
    lo,hi=wilson(250,250)
    assert .98<lo<.99 and hi==pytest.approx(1.)
    with pytest.raises(ValueError): wilson(1,0)

def test_aggregate_rejects_missing_shards(tmp_path):
    with pytest.raises(ValueError,match="incomplete"):
        aggregate(tmp_path,tmp_path/"out")

def test_native_independent_reference_audit():
    pytest.importorskip("mujoco")
    assert reference_audit(scenario(0))>=10.
    assert np.isfinite(reference_audit(scenario(1)))
