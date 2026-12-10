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
