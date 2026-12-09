import math
import pytest
from surgiguard.motion_conditioning import condition_velocity


def test_step_and_scale():
    state, output = condition_velocity((1, -2, 0), (0, 0, 0), dt_s=.01, cutoff_hz=2, scale=.25)
    a = 1-math.exp(-2*math.pi*2*.01)
    assert state == pytest.approx((a, -2*a, 0))
    assert output == pytest.approx(tuple(.25*v for v in state))


def test_constant_and_zero_scale():
    state, output = condition_velocity((1, 2, 3), (1, 2, 3), dt_s=.01, cutoff_hz=2, scale=0)
    assert state == pytest.approx((1, 2, 3))
    assert output == (0, 0, 0)


@pytest.mark.parametrize("dt,cutoff,scale", [(0,2,1),(.01,0,1),(.01,2,1.1),(.01,2,-1),(.01,float("nan"),1)])
def test_invalid_protocol(dt, cutoff, scale):
    with pytest.raises(ValueError):
        condition_velocity((0,0,0), (0,0,0), dt_s=dt, cutoff_hz=cutoff, scale=scale)


def test_dimension_and_finiteness():
    for command in [(0,0), (0,0,float("inf"))]:
        with pytest.raises(ValueError):
            condition_velocity(command, (0,0,0), dt_s=.01, cutoff_hz=2, scale=1)
