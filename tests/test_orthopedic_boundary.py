import pytest
from surgiguard.orthopedic_boundary import plane_clearance


@pytest.mark.parametrize("z,expected", [(.03,.02), (.01,0), (-.01,-.02)])
def test_signed_clearance(z, expected):
    assert plane_clearance((0,0,z), (0,0,0), (0,0,5),
                           tool_radius_m=.01) == pytest.approx(expected)


def test_oblique_translated_plane():
    assert plane_clearance((2,3,0), (1,2,0), (1,1,0)) == pytest.approx(2**.5)


@pytest.mark.parametrize("normal,radius", [((0,0,0),0), ((0,0),0),
    ((0,0,float("nan")),0), ((0,0,1),-1), ((0,0,1),float("inf"))])
def test_invalid_geometry(normal, radius):
    with pytest.raises(ValueError):
        plane_clearance((0,0,0), (0,0,0), normal, tool_radius_m=radius)
