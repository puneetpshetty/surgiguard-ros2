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


@pytest.mark.parametrize("load", [-.01, .01])
def test_native_clearance_tangential_response(load):
    import numpy as np
    from surgiguard.needle_grasp_fixture import retention_trace
    mj = pytest.importorskip("mujoco")
    model = mj.MjModel.from_xml_string(build_fixture(jaw_half_gap_m=.004))
    trace = retention_trace(mj, model, load_N=load, steps=10)
    assert trace.shape == (10, 4)
    assert np.allclose(trace[:, 0], .002*np.arange(1, 11))
    assert np.allclose(trace[:, 2:], 0)
    assert np.sign(trace[-1, 1]) == np.sign(load)
    assert np.allclose(trace[-1, 1], load/.002 * .002**2 * 55, atol=1e-8)


@pytest.mark.parametrize("kwargs", [{"load_N": float("nan")}, {"load_N": 0, "steps": 0},
                                    {"load_N": 0, "settle_steps": -1}])
def test_retention_invalid_input(kwargs):
    from surgiguard.needle_grasp_fixture import retention_trace
    with pytest.raises(ValueError):
        retention_trace(None, None, **kwargs)


@pytest.mark.parametrize("load", [-.01, .01])
def test_matched_retention_controls(load):
    import numpy as np
    from surgiguard.needle_grasp_fixture import matched_retention
    mj = pytest.importorskip("mujoco")
    traces, metrics = matched_retention(mj, load_N=load, steps=10)
    assert np.array_equal(traces["overlap"][:, 0], traces["clearance"][:, 0])
    assert metrics["clearance"]["bilateral_contact_fraction"] == 0
    assert np.isclose(metrics["clearance"]["peak_abs_displacement_m"], abs(load)/.002*.002**2*55)
    for name, trace in traces.items():
        assert np.isfinite(trace).all()
        assert 0 <= metrics[name]["bilateral_contact_fraction"] <= 1
        assert metrics[name]["peak_abs_displacement_m"] == np.max(np.abs(trace[:, 1]))


def test_retention_sweep_protocol(monkeypatch):
    import surgiguard.needle_grasp_fixture as fixture
    calls = []
    def fake(mj, **kwargs):
        calls.append(kwargs)
        return {}, {"overlap": {"peak_abs_displacement_m": 0.},
                    "clearance": {"peak_abs_displacement_m": .001}}
    monkeypatch.setattr(fixture, "matched_retention", fake)
    rows = fixture.retention_sweep(None, loads_N=(-.01, .01), frictions=(0., .5))
    assert len(rows) == len(calls) == 4
    assert [(r["friction"], r["load_N"]) for r in rows] == [(0., -.01), (0., .01), (.5, -.01), (.5, .01)]
    assert all(c["steps"] == 10 and c["settle_steps"] == 50 for c in calls)
    assert all(r["clearance"]["peak_abs_displacement_m"] == .001 for r in rows)


@pytest.mark.parametrize("kwargs", [{"loads_N": ()}, {"loads_N": (0., 0.)},
                                    {"frictions": (-1.,)}, {"frictions": (float("nan"),)}])
def test_retention_sweep_invalid(kwargs):
    from surgiguard.needle_grasp_fixture import retention_sweep
    with pytest.raises(ValueError):
        retention_sweep(None, **kwargs)

@pytest.mark.parametrize("kwargs", [{"travel_m": 0}, {"travel_m": .005},
                                    {"friction": -1}, {"initial_half_gap_m": float("nan")}])
def test_actuated_fixture_invalid(kwargs):
    from surgiguard.needle_grasp_fixture import build_actuated_fixture
    with pytest.raises(ValueError):
        build_actuated_fixture(**kwargs)


def test_actuated_fixture_structure():
    import xml.etree.ElementTree as ET
    from surgiguard.needle_grasp_fixture import build_actuated_fixture
    root = ET.fromstring(build_actuated_fixture())
    assert len(root.findall(".//freejoint")) == 1
    assert len(root.findall(".//joint")) == 2
    assert len(root.findall(".//actuator/position")) == 2
    assert root.find("equality") is None
    assert all(a.attrib["forcerange"] == "-1 1" for a in root.findall(".//actuator/position"))


def test_native_actuated_fixture_closure():
    from surgiguard.needle_grasp_fixture import build_actuated_fixture
    mj = pytest.importorskip("mujoco")
    model = mj.MjModel.from_xml_string(build_actuated_fixture())
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    assert model.nu == 2 and model.nv == 8
    assert contact_normals(mj, model, data) == (0., 0.)
    data.ctrl[:] = .0022
    for _ in range(250):
        mj.mj_step(model, data)
    mj.mj_forward(model, data)
    assert all(f > 0 for f in contact_normals(mj, model, data))


@pytest.mark.parametrize("kwargs", [{"close": 1}, {"load_N": float("nan")},
                                    {"closure_steps": 0}, {"load_steps": -1}])
def test_actuated_trace_invalid(kwargs):
    from surgiguard.needle_grasp_fixture import actuated_retention_trace
    args = dict(close=True, load_N=.01)
    args.update(kwargs)
    with pytest.raises(ValueError):
        actuated_retention_trace(None, None, **args)


@pytest.mark.parametrize("load", [-.01, .01])
def test_native_actuated_trace_protocol(load):
    import numpy as np
    from surgiguard.needle_grasp_fixture import build_actuated_fixture, actuated_retention_trace
    mj = pytest.importorskip("mujoco")
    model = mj.MjModel.from_xml_string(build_actuated_fixture())
    opened = actuated_retention_trace(mj, model, close=False, load_N=load)
    closed = actuated_retention_trace(mj, model, close=True, load_N=load)
    assert opened.shape == closed.shape == (260, 7)
    assert np.array_equal(opened[:, 0], closed[:, 0])
    assert np.allclose(opened[:, 0], .002*np.arange(1, 261))
    for trace in (opened, closed):
        assert np.isfinite(trace).all()
        assert np.all(trace[:250, 6] == 0)
        assert np.all(trace[250:, 6] == load)
    assert np.allclose(opened[:, 4:6], 0)
    assert np.all(closed[249, 4:6] > 0)
    assert np.allclose(opened[-1, 3], load/.002*.002**2*55, atol=1e-8)


def test_loaded_metrics_reference_and_contact():
    import numpy as np
    from surgiguard.needle_grasp_fixture import actuated_loaded_metrics
    a = np.zeros((4, 7))
    a[:, 0] = .002*np.arange(1, 5)
    a[:, 3] = [.001, .002, .003, .0015]
    a[2:, 4:6] = [[.1, .2], [.1, 0]]
    a[2:, 6] = -.01
    m = actuated_loaded_metrics(a, closure_steps=2, load_N=-.01)
    assert m["peak_abs_slip_m"] == pytest.approx(.001)
    assert m["final_signed_slip_m"] == pytest.approx(-.0005)
    assert m["bilateral_contact_fraction"] == .5
    assert m["mean_normal_asymmetry_N"] == pytest.approx(.1)


@pytest.mark.parametrize("column,value", [(0, .99), (4, -1), (6, .02), (3, float("nan"))])
def test_loaded_metrics_reject_bad_protocol(column, value):
    import numpy as np
    from surgiguard.needle_grasp_fixture import actuated_loaded_metrics
    a = np.zeros((3, 7))
    a[:, 0] = .002*np.arange(1, 4)
    a[1:, 6] = .01
    a[2, column] = value
    with pytest.raises(ValueError):
        actuated_loaded_metrics(a, closure_steps=1, load_N=.01)


def test_native_matched_actuated_retention():
    from surgiguard.needle_grasp_fixture import matched_actuated_retention
    mj = pytest.importorskip("mujoco")
    traces, metrics = matched_actuated_retention(mj, load_N=.01)
    assert traces["open"].shape == traces["closed"].shape == (260, 7)
    assert metrics["open"]["bilateral_contact_fraction"] == 0
    assert metrics["open"]["final_signed_slip_m"] == pytest.approx(.0011)


def test_unload_metrics_reference():
    import numpy as np
    from surgiguard.needle_grasp_fixture import actuated_unload_metrics
    a = np.zeros((5, 7))
    a[:, 0] = .002*np.arange(1, 6)
    a[:, 3] = [.001, .002, .004, .003, .0025]
    a[2, 6] = .01
    a[3, 4:6] = .1
    m = actuated_unload_metrics(a, closure_steps=2, load_steps=1, load_N=.01)
    assert m["final_signed_slip_m"] == pytest.approx(.002)
    assert m["residual_signed_slip_m"] == pytest.approx(.0005)
    assert m["unload_peak_abs_slip_m"] == pytest.approx(.001)
    assert m["unload_bilateral_contact_fraction"] == .5


@pytest.mark.parametrize("column,value", [(0, .99), (4, -1), (6, .01), (3, float("nan"))])
def test_unload_metrics_invalid(column, value):
    import numpy as np
    from surgiguard.needle_grasp_fixture import actuated_unload_metrics
    a = np.zeros((3, 7))
    a[:, 0] = .002*np.arange(1, 4)
    a[1, 6] = .01
    a[2, column] = value
    with pytest.raises(ValueError):
        actuated_unload_metrics(a, closure_steps=1, load_steps=1, load_N=.01)


def test_native_unload_free_body():
    from surgiguard.needle_grasp_fixture import build_actuated_fixture, actuated_retention_trace, actuated_unload_metrics
    mj = pytest.importorskip("mujoco")
    model = mj.MjModel.from_xml_string(build_actuated_fixture())
    a = actuated_retention_trace(mj, model, close=False, load_N=.01, load_steps=10, unload_steps=5)
    m = actuated_unload_metrics(a, closure_steps=250, load_steps=10, load_N=.01)
    assert a.shape == (265, 7)
    assert m["residual_signed_slip_m"] == pytest.approx(.0021)


@pytest.mark.parametrize("load", [-.01, 0., .01])
def test_native_matched_unloading(load):
    import numpy as np
    from surgiguard.needle_grasp_fixture import matched_actuated_unloading
    mj = pytest.importorskip("mujoco")
    traces, metrics = matched_actuated_unloading(mj, load_N=load)
    assert traces["open"].shape == traces["closed"].shape == (265, 7)
    assert np.array_equal(traces["open"][:, 0], traces["closed"][:, 0])
    assert metrics["open"]["residual_signed_slip_m"] == pytest.approx(load * .21)
    assert metrics["open"]["unload_bilateral_contact_fraction"] == 0
    assert all(np.all(t[-5:, 6] == 0) for t in traces.values())


@pytest.mark.parametrize("steps", [0, -1, True])
def test_matched_unloading_invalid_duration(steps):
    from surgiguard.needle_grasp_fixture import matched_actuated_unloading
    with pytest.raises(ValueError, match="positive unloading"):
        matched_actuated_unloading(None, load_N=.01, unload_steps=steps)


@pytest.mark.parametrize("load", [-.01, 0., .01])
def test_unloading_export_roundtrip(load):
    import csv
    import io
    import json
    import numpy as np
    from surgiguard.needle_grasp_fixture import export_actuated_unloading
    a = np.zeros((4, 7))
    a[:, 0] = .002*np.arange(1, 5)
    a[1:3, 6] = load
    a[:, 3] = [0., .001, .002, .003]
    args = dict(source_sha="a"*40, load_N=load, friction=.5,
                closure_steps=1, load_steps=2, unload_steps=1)
    traces = {"closed": a.copy(), "open": a}
    csv_text, summary = export_actuated_unloading(traces, **args)
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    assert len(rows) == 8
    assert [r["phase"] for r in rows[:4]] == ["closure", "loading", "loading", "unloading"]
    assert rows[0]["trial"] == "open" and rows[4]["trial"] == "closed"
    assert all(r["source_sha"] == args["source_sha"] for r in rows)
    assert float(rows[1]["applied_load_N"]) == load
    result = json.loads(summary)
    assert result["metrics"]["open"]["residual_signed_slip_m"] == pytest.approx(.003)
    assert result["source_sha"] == args["source_sha"]
    assert export_actuated_unloading(traces, **args) == (csv_text, summary)


@pytest.mark.parametrize("bad", ["sha", "length", "time", "load"])
def test_unloading_export_rejects_invalid(bad):
    import numpy as np
    from surgiguard.needle_grasp_fixture import export_actuated_unloading
    a = np.zeros((3, 7))
    a[:, 0] = .002*np.arange(1, 4)
    traces = {"open": a.copy(), "closed": a.copy()}
    args = dict(source_sha="a"*40, load_N=0., friction=.5,
                closure_steps=1, load_steps=1, unload_steps=1)
    if bad == "sha":
        args["source_sha"] = "short"
    elif bad == "length":
        traces["closed"] = a[:2]
    elif bad == "time":
        traces["closed"][1, 0] = .003
    else:
        traces["closed"][2, 6] = .01
    with pytest.raises(ValueError):
        export_actuated_unloading(traces, **args)


def test_native_grasp_runner(tmp_path):
    import csv
    import json
    pytest.importorskip("mujoco")
    from surgiguard.needle_grasp_runner import main
    out = tmp_path / "trial"
    assert main([str(out), "--source-sha", "a"*40, "--load-N", "0"]) == 0
    summary = json.loads((out / "summary.json").read_text())
    assert summary["source_sha"] == "a"*40
    assert summary["load_N"] == 0
    with (out / "telemetry.csv").open() as stream:
        assert len(list(csv.DictReader(stream))) == 530
    with pytest.raises(SystemExit):
        main([str(out), "--source-sha", "a"*40])


@pytest.mark.parametrize("extra", [["--source-sha", "short"],
                                  ["--friction", "-1"],
                                  ["--load-N", "nan"],
                                  ["--unload-steps", "0"]])
def test_grasp_runner_invalid(tmp_path, extra):
    from surgiguard.needle_grasp_runner import main
    out = tmp_path / "trial"
    with pytest.raises(SystemExit):
        main([str(out), "--source-sha", "a"*40, *extra])
    assert not out.exists()


def test_native_grasp_frame_callback():
    from surgiguard.needle_grasp_fixture import matched_actuated_unloading
    mj = pytest.importorskip("mujoco")
    seen = []
    def capture(name, k, model, data):
        seen.append((name, k, float(data.time)))
    traces, _ = matched_actuated_unloading(mj, load_N=0., closure_steps=2,
        load_steps=1, unload_steps=1, frame_callback=capture)
    assert [(name, k) for name, k, _ in seen] == [(name, k) for name in ("open", "closed") for k in range(4)]
    for name in traces:
        assert [t for n, _, t in seen if n == name] == pytest.approx(traces[name][:, 0])
