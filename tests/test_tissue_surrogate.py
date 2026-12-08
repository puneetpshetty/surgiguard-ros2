import pytest
from surgiguard.tissue_surrogate import indentation_force


@pytest.mark.parametrize("depth,velocity,expected", [
    (-.001, .01, 0.), (0., .01, 0.), (.001, 0., .08),
    (.001, .01, .084), (.001, -.01, .076), (.001, -1., 0.),
])
def test_indentation(depth, velocity, expected):
    assert indentation_force(depth, velocity) == pytest.approx(expected)


@pytest.mark.parametrize("kwargs", [
    {"stiffness_N_m": 0.}, {"damping_N_s_m": -1.},
    {"stiffness_N_m": float("inf")},
])
def test_invalid_coefficients(kwargs):
    with pytest.raises(ValueError):
        indentation_force(.001, 0., **kwargs)


def test_nonfinite_depth():
    with pytest.raises(ValueError):
        indentation_force(float("nan"), 0.)
