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


from surgiguard.orthopedic_boundary import project_plane_velocity


@pytest.mark.parametrize("z,vz,expected", [
    (.03,-.4,-.2), (.01,-.4,0.), (0.,-.4,0.),
    (0.,.4,.4), (.03,-.1,-.1)])
def test_projection(z, vz, expected):
    result = project_plane_velocity((0,0,z), (.2,.3,vz), (0,0,0),
                                    (0,0,5), dt_s=.1, tool_radius_m=.01)
    assert result == pytest.approx((.2,.3,expected))


def test_oblique_projection():
    result = project_plane_velocity((0,0,0), (-2,0,3), (0,0,0),
                                    (1,1,0), dt_s=.1)
    assert result == pytest.approx((-1,1,3))


@pytest.mark.parametrize("dt", [0., -1., float("nan")])
def test_projection_invalid_dt(dt):
    with pytest.raises(ValueError):
        project_plane_velocity((0,0,0), (0,0,0), (0,0,0),
                               (0,0,1), dt_s=dt)


from surgiguard.orthopedic_boundary import project_plane_velocities


def test_corner_projection():
    planes = [((0,0,0),(1,0,0)), ((0,0,0),(0,1,0))]
    assert project_plane_velocities((.02,.03,0), (-1,-1,.4), planes,
        dt_s=.1, tool_radius_m=.01) == pytest.approx((-.1,-.2,.4))


def test_oblique_corner():
    planes = [((0,0,0),(1,0,0)), ((0,0,0),(-1,1,0))]
    result = project_plane_velocities((0,0,0), (-1,-2,3), planes, dt_s=.1)
    assert result == pytest.approx((0,0,3), abs=1e-9)


def test_opposing_planes():
    planes = [((0,0,0),(1,0,0)), ((0,0,0),(-1,0,0))]
    assert project_plane_velocities((0,0,0), (2,3,4), planes,
        dt_s=.1) == pytest.approx((0,3,4))


def test_empty_planes():
    assert project_plane_velocities((0,0,0), (1,2,3), [], dt_s=.1) == (1,2,3)


def test_iteration_exhaustion():
    planes = [((0,0,0),(1,0,0)), ((0,0,0),(-1,1,0))]
    with pytest.raises(RuntimeError):
        project_plane_velocities((0,0,0), (-1,-2,3), planes,
                                 dt_s=.1, max_iterations=1)


from surgiguard.orthopedic_boundary import boundary_trajectory


def test_matched_corner_trajectory():
    rows, metrics = boundary_trajectory()
    assert len(rows) == metrics["samples"] == 100
    assert metrics["raw_min_clearance_m"] == pytest.approx(-.015)
    assert metrics["projected_min_clearance_m"] >= -1e-12
    assert rows[-1][2] == pytest.approx((.005,.005,.01))
    assert metrics["command_distortion_rmse_m_s"] > 0


def test_matched_inward_trajectory():
    rows, metrics = boundary_trajectory(command_m_s=(.01,.02,.03))
    assert all(row[1] == row[2] for row in rows)
    assert metrics["command_distortion_rmse_m_s"] == 0


def test_trajectory_initial_penetration():
    rows, metrics = boundary_trajectory(initial_m=(0.,.03,0.))
    assert metrics["projected_min_clearance_m"] == pytest.approx(-.005)
    assert rows[-1][2][0] == pytest.approx(0.)


@pytest.mark.parametrize("kwargs", [{"steps":0}, {"dt_s":0}, {"tool_radius_m":-1}])
def test_invalid_trajectory(kwargs):
    with pytest.raises(ValueError):
        boundary_trajectory(**kwargs)


from surgiguard.orthopedic_boundary import boundary_evidence
import csv
import io
import json


def test_boundary_evidence_consistency():
    sha = "a" * 40
    csv_text, summary = boundary_evidence(source_sha=sha)
    assert (csv_text, summary) == boundary_evidence(source_sha=sha)
    data = json.loads(summary)
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    assert data["source_sha"] == sha
    assert data["provenance"] == "caller_asserted"
    assert len(rows) == data["metrics"]["samples"] == 100
    assert float(rows[-1]["projected_x_m"]) == pytest.approx(.005)
    assert min(float(r["raw_clearance_m"]) for r in rows) == pytest.approx(
        data["metrics"]["raw_min_clearance_m"])


def test_boundary_evidence_initial_penetration():
    _, summary = boundary_evidence(source_sha="b"*40, initial_m=(0,.03,0))
    assert json.loads(summary)["metrics"]["projected_min_clearance_m"] == pytest.approx(-.005)


@pytest.mark.parametrize("sha", ["abc", "A"*40, None])
def test_boundary_evidence_invalid_sha(sha):
    with pytest.raises(ValueError):
        boundary_evidence(source_sha=sha)
