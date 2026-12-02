import pytest
from surgiguard.swept import swept_clearance

def test_tunneling():
    assert swept_clearance([-2,0],[2,0],[0,0],[0,0],1)==pytest.approx((-1,-1))

def test_relative_motion():
    assert swept_clearance([-2,0],[2,0],[2,0],[-2,0],.5)==pytest.approx((-.5,-.5))

def test_curvature_bound():
    assert swept_clearance([0,2],[1,2],[0,0],[1,0],1,8,.5)==pytest.approx((1,.75))

def test_stationary_3d():
    assert swept_clearance([0,0,2],[0,0,2],[0,0,0],[0,0,0],1)==pytest.approx((1,1))

def test_invalid():
    with pytest.raises(ValueError):swept_clearance([0,0],[0,0],[0,0],[0,0],-1)
