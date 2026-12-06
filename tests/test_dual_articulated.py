import xml.etree.ElementTree as ET
import numpy as np
import pytest

from surgiguard.dual_articulated import (
    MODEL, NAMES, command, setup, home, cross_contacts, clearance, experiment, summarize,
)


def test_complete_dual_geometry_and_motor_names():
    root = ET.parse(MODEL).getroot()
    assert [j.get("name") for j in root.findall(".//worldbody//joint")] == list(NAMES)
    assert [a.get("joint") for a in root.findall("./actuator/motor")] == list(NAMES)
    assert [a.get("name") for a in root.findall("./actuator/motor")] == [n+"_motor" for n in NAMES]
    geoms = root.findall(".//worldbody//geom")
    names = [g.get("name") for g in geoms]
    assert len(names) == len(set(names))
    for p, mask, other in (("a", "1", "2"), ("b", "2", "1")):
        group = [g for g in geoms if g.get("name").startswith(p+"_")]
        assert len(group) >= 14
        assert all(g.get("contype") == mask and g.get("conaffinity") == other for g in group)
        for link in ("shaft", "wrist_pitch_link", "wrist_yaw_link", "jaw_right_link", "jaw_left_link"):
            assert p+"_"+link in names


def test_paired_command_bounds_and_equal_distal_targets():
    root = ET.parse(MODEL).getroot()
    bounds = np.array([list(map(float, j.get("range").split())) for j in root.findall(".//worldbody//joint")])
    for t in np.linspace(0, 4, 401):
        a, b = command(t, False), command(t, True)
        assert np.all(a >= bounds[:, 0]) and np.all(a <= bounds[:, 1])
        assert np.all(b >= bounds[:, 0]) and np.all(b <= bounds[:, 1])
        np.testing.assert_allclose(np.delete(a, [0, 7]), np.delete(b, [0, 7]))


def test_native_cross_contact_geometry():
    pytest.importorskip("mujoco")
    mj, m, groups = setup()
    d = home(mj, m)
    assert cross_contacts(mj, m, d, groups)[0] == 0
    assert clearance(mj, m, d, groups) > .01
    d.qpos[0], d.qpos[7] = .65, -.65
    d.qpos[2] = d.qpos[9] = .09 / np.sin(.65)
    mj.mj_forward(m, d)
    assert cross_contacts(mj, m, d, groups)[0] > 0
    assert clearance(mj, m, d, groups) <= 0.


def test_native_paired_motion_telemetry():
    pytest.importorskip("mujoco")
    x = experiment()
    assert x.shape == (2, 2000, 31)
    np.testing.assert_allclose(np.diff(x[:, :, 0], axis=1), .002)
    assert np.isfinite(x).all()
    assert np.ptp(x[0, :, 17]) > .1
    assert np.ptp(x[0, :, 20]) > .05
    r = summarize(x)
    assert r["crossing"]["samples"] == r["separated"]["samples"] == 2000
