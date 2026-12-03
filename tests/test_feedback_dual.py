import numpy as np
import pytest
from pathlib import Path
from surgiguard.feedback_dual import clearance,bound,govern
from surgiguard.native_dual import run

Q=np.array([0.,0.,.105,0.,0.,.105])
def test_clear_request():
    target,status=govern(Q,np.zeros(6),Q,.07)
    assert status=="pass"
    np.testing.assert_array_equal(target,Q)

def test_conflict():
    request=Q.copy();request[[0,3]]=[.55,-.55]
    target,status=govern(Q,np.zeros(6),request,.07)
    assert status in ("asymmetric","symmetric")
    assert clearance(target,.07)>=.006

def test_bound():
    rng=np.random.default_rng(19)
    for _ in range(20):
        a=Q+rng.uniform(-.01,.01,6);b=Q+rng.uniform(-.01,.01,6)
        assert bound(a,b,.07)<=min(clearance(x,.07) for x in np.linspace(a,b,31))+1e-12

def test_unresolved():
    q=Q.copy();q[[0,3]]=[.55,-.55]
    _,status=govern(q,np.zeros(6),q,.07)
    assert status=="unresolved"

def test_invalid():
    with pytest.raises(ValueError):govern(Q,np.zeros(6),Q,0)

def test_native_feedback():
    pytest.importorskip("mujoco")
    source=(Path(__file__).resolve().parents[1]/"models/gimbal.xml").read_text()
    x=run(source,"feedback",.07)
    assert x.shape==(2000,10) and np.isfinite(x).all()
