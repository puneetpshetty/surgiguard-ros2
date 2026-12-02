import numpy as np
import pytest
from surgiguard.shaft import segment_distance,capsule_clearance,interval_audit

@pytest.mark.parametrize('a,b,c,d,expected',[
 ([0,0,0],[2,0,0],[1,-1,0],[1,1,0],0.),
 ([0,0,0],[2,0,0],[1,-1,3],[1,1,3],3.),
 ([0,0,0],[2,0,0],[0,2,0],[2,2,0],2.),
 ([0,0,0],[2,0,0],[3,0,0],[4,0,0],1.),
 ([0,0,0],[0,0,0],[1,0,0],[3,0,0],1.),
 ([0,0,0],[0,0,0],[0,3,4],[0,3,4],5.),
])
def test_analytic(a,b,c,d,expected):
    assert segment_distance(a,b,c,d)==pytest.approx(expected)
    assert segment_distance(d,c,b,a)==pytest.approx(expected)

def test_crossing_between_frames():
    a=np.array([[-1,0,0],[1,0,0],[0,-1,-1],[0,1,-1]],float)
    b=a.copy();b[2:,2]=1
    assert capsule_clearance(*a,.1,.1)>0 and capsule_clearance(*b,.1,.1)>0
    r=interval_audit(a,b,.1,.1)
    assert r.sampled_min==pytest.approx(-.2) and r.lower_bound<=r.sampled_min

def test_uncertainty():
    a=np.array([[0,0,0],[1,0,0],[0,1,0],[1,1,0]])
    assert interval_audit(a,a,.1,.1,uncertainty=.2).lower_bound==pytest.approx(.6)

def test_random_conservative_bound():
    rng=np.random.default_rng(42)
    for _ in range(30):
        a,b=rng.normal(size=(2,4,3))
        coarse=interval_audit(a,b,.1,.2,subdivisions=8)
        dense=interval_audit(a,b,.1,.2,subdivisions=128)
        assert coarse.lower_bound<=dense.sampled_min+1e-12
        assert dense.sampled_min<=coarse.sampled_min+1e-12

@pytest.mark.parametrize('radius,subdivisions,uncertainty',[(-1,8,0),(.1,0,0),(.1,8,-1),(.1,8,float('nan'))])
def test_invalid(radius,subdivisions,uncertainty):
    a=np.zeros((4,3))
    with pytest.raises(ValueError): interval_audit(a,a,radius,.1,subdivisions,uncertainty)
