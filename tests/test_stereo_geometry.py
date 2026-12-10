import pytest
from surgiguard.stereo_geometry import project_stereo, reconstruct_stereo

K = dict(fx=600., fy=580., cx=320., cy=240., baseline_m=.05)


@pytest.mark.parametrize("point", [(0.,0.,.5), (.03,-.02,.2), (-.1,.04,2.)])
def test_roundtrip(point):
    uv = project_stereo(point, **K)
    assert uv[0]-uv[2] == pytest.approx(K["fx"]*K["baseline_m"]/point[2])
    assert reconstruct_stereo(uv[:2], uv[2:], **K) == pytest.approx(point)


@pytest.mark.parametrize("point", [(0,0,0), (0,0,-1), (0,float("nan"),1)])
def test_invalid_point(point):
    with pytest.raises(ValueError):
        project_stereo(point, **K)


@pytest.mark.parametrize("right", [(320,240), (321,240), (300,241)])
def test_invalid_match(right):
    with pytest.raises(ValueError):
        reconstruct_stereo((320,240), right, **K)

from surgiguard.stereo_geometry import depth_uncertainty


def test_depth_uncertainty_scaling():
    assert depth_uncertainty(60, .5, fx=600, baseline_m=.05) == pytest.approx((.5, .5*.5/60))
    z, sigma = depth_uncertainty(30, .5, fx=600, baseline_m=.05)
    assert (z, sigma) == pytest.approx((1., 1./60))


def test_zero_uncertainty():
    assert depth_uncertainty(60, 0, fx=600, baseline_m=.05) == pytest.approx((.5, 0))


@pytest.mark.parametrize("d,s", [(0,1), (-1,1), (1,-1), (1,float("nan"))])
def test_invalid_uncertainty(d,s):
    with pytest.raises(ValueError):
        depth_uncertainty(d,s,fx=600,baseline_m=.05)


from surgiguard.stereo_geometry import tracking_benchmark


def test_tracking_zero_noise():
    points = [(0., 0., .5), (.03, -.02, .2)]
    r = tracking_benchmark(points, disparity_sigma_px=0, **K)
    assert r["accepted"] == 2 and r["rejected"] == 0
    assert r["position_rmse_m"] == pytest.approx(0., abs=1e-12)
    assert r["predicted_depth_rms_sigma_m"] == 0


def test_tracking_repeatability_and_small_noise():
    points = [(0., 0., .5)] * 2000
    r = tracking_benchmark(points, seed=42, **K)
    assert r == tracking_benchmark(points, seed=42, **K)
    assert r["accepted"] == len(points)
    assert r["depth_rmse_m"] == pytest.approx(r["predicted_depth_rms_sigma_m"], rel=.1)


def test_tracking_rejection(monkeypatch):
    import random
    monkeypatch.setattr(random.Random, "gauss", lambda *args: 1000.)
    r = tracking_benchmark([(0., 0., .5)], **K)
    assert r["rejected"] == 1 and r["accepted"] == 0
    assert r["depth_rmse_m"] is None
    assert r["rows"][0]["estimate_m"] is None


@pytest.mark.parametrize("points,sigma", [([], .5), ([(0,0,-1)], .5),
                                         ([(0,0,1)], -1), ([(0,0,1)], float("nan"))])
def test_tracking_invalid(points, sigma):
    with pytest.raises(ValueError):
        tracking_benchmark(points, disparity_sigma_px=sigma, **K)


from surgiguard.stereo_geometry import servo_velocity


def test_servo_norm_limit():
    v = servo_velocity((0,0,0), (3,4,0), gain_per_s=2,
                       max_speed_m_s=.1, dt_s=.01)
    assert v == pytest.approx((.06,.08,0))


def test_servo_no_overshoot():
    assert servo_velocity((0,0,0), (.01,0,0), gain_per_s=100,
                          max_speed_m_s=1, dt_s=.1) == pytest.approx((.1,0,0))


@pytest.mark.parametrize("target", [None, (0,0,0)])
def test_servo_hold(target):
    assert servo_velocity((0,0,0), target, gain_per_s=2,
                          max_speed_m_s=.1, dt_s=.01) == (0,0,0)


@pytest.mark.parametrize("gain,speed,dt", [(-1,1,1),(1,-1,1),(1,1,0),(1,1,float("nan"))])
def test_servo_invalid(gain,speed,dt):
    with pytest.raises(ValueError):
        servo_velocity((0,0,0),(1,0,0),gain_per_s=gain,max_speed_m_s=speed,dt_s=dt)


def test_servo_invalid_target():
    with pytest.raises(ValueError):
        servo_velocity((0,0,0),(float("nan"),0,0),gain_per_s=1,max_speed_m_s=1,dt_s=1)


from surgiguard.stereo_geometry import servo_trajectory_benchmark

SERVO = dict(gain_per_s=10., max_speed_m_s=.2, dt_s=.1)


def test_servo_trajectory_matched_perfect():
    r = servo_trajectory_benchmark([(0,0,.5)]*30, (0,0,.2),
                                   disparity_sigma_px=0, **K, **SERVO)
    assert r["missing_samples"] == 0
    assert r["stereo_rmse_m"] == pytest.approx(r["truth_rmse_m"])
    assert r["stereo_final_error_m"] == pytest.approx(0, abs=1e-12)


def test_servo_trajectory_dropout_and_resume():
    r = servo_trajectory_benchmark([(0,0,.5)]*30, (0,0,.2),
                                   dropout_indices=[1,2], disparity_sigma_px=0,
                                   **K, **SERVO)
    assert r["forced_dropouts"] == r["missing_samples"] == 2
    for i in (1,2):
        assert r["rows"][i]["stereo_velocity_m_s"] == (0,0,0)
        assert r["rows"][i]["stereo_position_m"] == r["rows"][i-1]["stereo_position_m"]
    assert r["rows"][3]["stereo_velocity_m_s"][2] > 0
    assert r["stereo_final_error_m"] == pytest.approx(0, abs=1e-12)
    assert r["stereo_rmse_m"] > r["truth_rmse_m"]


@pytest.mark.parametrize("drops", [[-1], [3], [1,1], [True]])
def test_servo_trajectory_invalid_dropout(drops):
    with pytest.raises(ValueError):
        servo_trajectory_benchmark([(0,0,.5)]*3, (0,0,.2),
                                   dropout_indices=drops, **K, **SERVO)


from surgiguard.stereo_geometry import servo_evidence


def test_servo_evidence_repeatable_and_missing():
    import csv
    import io
    import json
    args = dict(source_sha="a"*40, dropout_indices=[2, 0],
                disparity_sigma_px=0, **K, **SERVO)
    points = [(0,0,.5)]*4
    csv_text, summary_text = servo_evidence(points, (0,0,.2), **args)
    assert (csv_text, summary_text) == servo_evidence(points, (0,0,.2), **args)
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    summary = json.loads(summary_text)
    assert summary["source_sha"] == "a"*40
    assert summary["protocol"]["dropout_indices"] == [0,2]
    assert summary["missing_samples"] == 2
    assert rows[0]["estimate_m_z"] == ""
    assert rows[0]["stereo_velocity_m_s_z"] == "0.0"
    assert float(rows[1]["post_step_time_s"]) == pytest.approx(.2)
    expected = servo_trajectory_benchmark(points, (0,0,.2),
                                         dropout_indices=[2,0],
                                         disparity_sigma_px=0, **K, **SERVO)
    assert summary["stereo_rmse_m"] == expected["stereo_rmse_m"]


@pytest.mark.parametrize("sha", ["", "a"*39, "g"*40, None])
def test_servo_evidence_invalid_sha(sha):
    with pytest.raises(ValueError):
        servo_evidence([(0,0,.5)], (0,0,.2), source_sha=sha, **K, **SERVO)
