import numpy as np
import pytest
from surgiguard.modular_twin import NAMES,HOME
from surgiguard.trajectory_contract import validate

LIMITS=np.tile([[-1,1],[-.7,.7],[.04,.16],[-3.14,3.14],[-.8,.8],[-.8,.8],[0,.65],[0,.65]],(2,1))

def test_reordered_waypoints_and_interpolation():
    q=HOME.copy();q[3]=.5;q[11]=-.5
    p=validate(list(reversed(NAMES)),[2.],[q[::-1]],HOME,LIMITS)
    np.testing.assert_allclose(p.sample(0),HOME)
    np.testing.assert_allclose(p.sample(1),(HOME+q)/2)
    np.testing.assert_allclose(p.sample(3),q)

@pytest.mark.parametrize("fault",["duplicate","nonfinite","nonmonotonic","out_of_range","speed","jump"])
def test_reject_invalid_trajectory(fault):
    names=list(NAMES);t=[1.,2.];q=np.stack([HOME,HOME])
    if fault=="duplicate":names[-1]=names[0]
    elif fault=="nonfinite":q[0,0]=np.nan
    elif fault=="nonmonotonic":t=[1.,1.]
    elif fault=="out_of_range":q[1,3]=4.
    elif fault=="speed":q[0,2]=.16
    else:t=[0.,2.];q[0,3]=.5
    with pytest.raises(ValueError):validate(names,t,q,HOME,LIMITS)
