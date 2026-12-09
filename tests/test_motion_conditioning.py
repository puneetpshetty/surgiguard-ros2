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


from surgiguard.motion_conditioning import sinusoidal_response


@pytest.mark.parametrize("scale", [0., .25, 1.])
def test_sampled_response_matches_discrete_transfer(scale):
    import cmath
    dt, frequency, cutoff = .005, 10., 2.
    result = sinusoidal_response(frequency_hz=frequency, dt_s=dt,
                                 cutoff_hz=cutoff, scale=scale,
                                 samples_per_cycle=20, settle_cycles=100)
    alpha = -math.expm1(-2 * math.pi * cutoff * dt)
    transfer = alpha / (1 - (1-alpha)*cmath.exp(-2j*math.pi*frequency*dt))
    assert result["filter_gain"] == pytest.approx(abs(transfer), abs=1e-9)
    assert result["output_gain"] == pytest.approx(scale*abs(transfer), abs=1e-9)
    assert result["filter_phase_delay_s"] == pytest.approx(
        -cmath.phase(transfer)/(2*math.pi*frequency), abs=1e-9)
    assert result["measurement_samples"] == 100
    if scale == 0:
        assert result["output_phase_delay_s"] is None


def test_response_rejects_noninteger_cycle():
    with pytest.raises(ValueError):
        sinusoidal_response(frequency_hz=10, dt_s=.005, cutoff_hz=2,
                            scale=1, samples_per_cycle=19)
