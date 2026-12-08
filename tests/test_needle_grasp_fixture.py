import pytest
from surgiguard.needle_grasp_fixture import build_fixture, contact_normals


@pytest.mark.parametrize("gap,expected", [(.0018, True), (.004, False)])
def test_native_contact_controls(gap, expected):
    mj = pytest.importorskip("mujoco")
    model = mj.MjModel.from_xml_string(build_fixture(jaw_half_gap_m=gap))
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    assert model.nq == 7 and model.nv == 6
    left, right = contact_normals(mj, model, data)
    assert (left > 0) == expected
    assert (right > 0) == expected


@pytest.mark.parametrize("kwargs", [{"jaw_half_gap_m": 0}, {"friction": -1},
                                    {"friction": float("nan")}])
def test_invalid_fixture(kwargs):
    with pytest.raises(ValueError):
        build_fixture(**kwargs)
