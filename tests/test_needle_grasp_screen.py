import pytest
from surgiguard.needle_grasp_screen import screen_pinch


def evaluate(**overrides):
    params = dict(separation_m=.01, normal_per_contact_N=.2,
                  friction=.5, tangential_load_N=.1, moment_Nm=0.)
    params.update(overrides)
    return screen_pinch(**params)


def test_balanced_load_and_capacity():
    result = evaluate()
    assert result.left_tangent_N == result.right_tangent_N == .05
    assert result.margin_N == pytest.approx(.05)
    assert result.feasible


@pytest.mark.parametrize("moment", [-.001, .001])
def test_moment_induced_slip(moment):
    result = evaluate(moment_Nm=moment)
    assert result.left_tangent_N + result.right_tangent_N == pytest.approx(.1)
    assert .005 * (result.right_tangent_N-result.left_tangent_N) == pytest.approx(moment)
    assert result.margin_N == pytest.approx(-.05)
    assert not result.feasible


def test_zero_friction_and_zero_load():
    assert not evaluate(friction=0.).feasible
    assert evaluate(friction=0., tangential_load_N=0.).feasible


@pytest.mark.parametrize("bad", [dict(separation_m=0.), dict(friction=-1.),
                                 dict(normal_per_contact_N=-1.),
                                 dict(moment_Nm=float("nan"))])
def test_invalid_inputs(bad):
    with pytest.raises(ValueError):
        evaluate(**bad)
