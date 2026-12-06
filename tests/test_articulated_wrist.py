import xml.etree.ElementTree as ET
import numpy as np
import pytest
from surgiguard.articulated_wrist import JOINTS, MODEL, HOME, target, setup, advance, experiment, summarize


def test_xml_motor_and_collision_mapping():
    root = ET.parse(MODEL).getroot()
    assert [j.attrib["name"] for j in root.findall(".//worldbody//joint")] == list(JOINTS)
    assert [m.attrib["joint"] for m in root.findall("./actuator/motor")] == list(JOINTS)
    assert len(root.findall(".//site[@name='jaw_right_tip']")) == 1
    for name in ("shaft", "wrist_pitch_link", "wrist_yaw_link", "jaw_right_link", "jaw_left_link"):
        g = root.find(f".//geom[@name='{name}']")
        assert g is not None and g.attrib["contype"] == "1" and float(g.attrib["mass"]) > 0


def test_command_bounds():
    root = ET.parse(MODEL).getroot()
    bounds = np.array([list(map(float, j.attrib["range"].split())) for j in root.findall(".//worldbody//joint")])
    for t in np.linspace(0, 4, 401):
        q = target(t)
        assert np.all(q >= bounds[:, 0]) and np.all(q <= bounds[:, 1])
    np.testing.assert_allclose(target(0), HOME)


def test_native_load_and_link_motion():
    pytest.importorskip("mujoco")
    mj, m, d = setup()
    np.testing.assert_allclose(d.qpos, HOME)
    initial = d.site_xpos.copy()
    command = HOME.copy()
    command[3:] = [.35, -.25, .4, .4]
    for _ in range(750):
        advance(mj, m, d, command)
    assert np.max(np.abs(d.qpos[3:] - command[3:])) < .12
    assert np.max(np.linalg.norm(d.site_xpos-initial, axis=1)) > .005
    assert np.isfinite(d.xpos).all()


def test_native_motion_telemetry():
    pytest.importorskip("mujoco")
    x = experiment()
    r = summarize(x)
    assert x.shape == (2000, 30)
    np.testing.assert_allclose(np.diff(x[:, 0]), .002)
    assert min(r["wrist_range_rad"]) > .25
    assert r["jaw_gap_mm"][1]-r["jaw_gap_mm"][0] > 3
    assert np.any(np.abs(x[:, 22:29]) > 1e-6)


def test_render_buffer_capacity():
    visual = ET.parse(MODEL).getroot().find("./visual/global")
    assert int(visual.attrib["offwidth"]) >= 800
    assert int(visual.attrib["offheight"]) >= 600
