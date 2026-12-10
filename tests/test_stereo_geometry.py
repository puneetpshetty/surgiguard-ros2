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


def test_tracking_seeded_mixed_acceptance_metrics():
    import math
    points = [(0., 0., .5), (.1, -.1, 30.), (-.1, .1, 30.), (0., 0., 30.)]
    r = tracking_benchmark(points, disparity_sigma_px=2., seed=42, **K)
    assert (r["samples"], r["accepted"], r["rejected"]) == (4, 3, 1)
    assert [row["truth_m"] for row in r["rows"]] == points
    accepted = [row for row in r["rows"] if row["estimate_m"] is not None]
    rejected = [row for row in r["rows"] if row["estimate_m"] is None]
    assert all(row["disparity_px"] > 0 for row in accepted)
    assert all(row["disparity_px"] <= 0 for row in rejected)
    n = len(accepted)
    assert r["position_rmse_m"] == pytest.approx(math.sqrt(sum(
        math.dist(row["truth_m"], row["estimate_m"])**2 for row in accepted) / n))
    assert r["depth_rmse_m"] == pytest.approx(math.sqrt(sum(
        (row["truth_m"][2] - row["estimate_m"][2])**2 for row in accepted) / n))
    assert r["predicted_depth_rms_sigma_m"] == pytest.approx(math.sqrt(sum(
        row["predicted_depth_sigma_m"]**2 for row in accepted) / n))
