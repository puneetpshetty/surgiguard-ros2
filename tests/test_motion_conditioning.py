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


from surgiguard.motion_conditioning import mixed_motion_response


def test_mixed_tones_match_independent_response():
    result = mixed_motion_response()
    for hz, key in [(1., "voluntary_gain"), (10., "tremor_gain")]:
        reference = sinusoidal_response(frequency_hz=hz, dt_s=.005,
                                        cutoff_hz=2., scale=.25,
                                        samples_per_cycle=round(200/hz))
        assert result[key] == pytest.approx(reference["filter_gain"], abs=1e-9)
    assert result["voluntary_gain"] > result["tremor_gain"]
    assert result["raw_tracking_rmse_m_s"] == pytest.approx(.25*.004/math.sqrt(2))
    assert result["measurement_samples"] == 1000


def test_mixed_zero_scale():
    result = mixed_motion_response(scale=0)
    assert result["raw_tracking_rmse_m_s"] == result["filtered_tracking_rmse_m_s"] == 0
    assert result["tremor_gain"] > 0


@pytest.mark.parametrize("kwargs", [{"tremor_hz":100}, {"voluntary_hz":1.5},
                                    {"window_s":.999}, {"tremor_m_s":0}])
def test_mixed_invalid_protocol(kwargs):
    with pytest.raises(ValueError):
        mixed_motion_response(**kwargs)


from surgiguard.motion_conditioning import motion_evidence


def test_motion_evidence_roundtrip():
    import csv
    import io
    import json
    sha = "a" * 40
    csv_text, summary = motion_evidence(source_sha=sha)
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    data = json.loads(summary)
    assert data["source_sha"] == sha
    assert data["metrics"] == mixed_motion_response()
    assert len(rows) == data["metrics"]["measurement_samples"]
    assert float(rows[0]["time_s"]) == pytest.approx(10.)
    errors = [(float(r["output_m_s"]) - .25 * float(r["intended_m_s"]))**2
              for r in rows]
    assert math.sqrt(sum(errors)/len(errors)) == pytest.approx(
        data["metrics"]["filtered_tracking_rmse_m_s"])
    assert (csv_text, summary) == motion_evidence(source_sha=sha)


@pytest.mark.parametrize("sha", ["abc", "g"*40, None])
def test_motion_evidence_invalid_sha(sha):
    with pytest.raises(ValueError):
        motion_evidence(source_sha=sha)


def test_motion_evidence_invalid_protocol():
    with pytest.raises(ValueError):
        motion_evidence(source_sha="a"*40, scale=2.)
