"""Isolated synthetic free-needle contact fixture, not an OEM gripper."""
from math import isfinite


def build_fixture(*, jaw_half_gap_m: float = .0018, friction: float = .5):
    """Return MJCF with a free capsule and two fixed opposing jaw surfaces."""
    if not isfinite(jaw_half_gap_m) or jaw_half_gap_m <= 0:
        raise ValueError("invalid jaw gap")
    if not isfinite(friction) or friction < 0:
        raise ValueError("invalid friction")
    x = jaw_half_gap_m + .002
    return f"""<mujoco model="synthetic_pinch">
      <compiler angle="radian"/>
      <option timestep=".002" gravity="0 0 0"/>
      <worldbody>
        <geom name="left_jaw" type="box" pos="{-x} 0 0" size=".002 .01 .01" friction="{friction} .005 .0001"/>
        <geom name="right_jaw" type="box" pos="{x} 0 0" size=".002 .01 .01" friction="{friction} .005 .0001"/>
        <body name="free_needle">
          <freejoint/>
          <geom name="needle" type="capsule" size=".002 .006" mass=".002" friction="{friction} .005 .0001"/>
        </body>
      </worldbody>
    </mujoco>"""


def contact_normals(mj, model, data):
    """Sum solver normal magnitudes by named jaw, excluding unrelated contacts."""
    needle = mj.mj_name2id(model, mj.mjtObj.mjOBJ_GEOM, "needle")
    jaws = [mj.mj_name2id(model, mj.mjtObj.mjOBJ_GEOM, n)
            for n in ("left_jaw", "right_jaw")]
    if min([needle, *jaws]) < 0:
        raise ValueError("missing fixture geometry")
    import numpy as np
    totals = [0., 0.]
    for i in range(data.ncon):
        c = data.contact[i]
        for j, jaw in enumerate(jaws):
            if {c.geom1, c.geom2} == {needle, jaw}:
                wrench = np.zeros(6)
                mj.mj_contactForce(model, data, i, wrench)
                if not isfinite(wrench[0]):
                    raise ValueError("nonfinite contact force")
                totals[j] += max(0., float(wrench[0]))
    return tuple(totals)


def retention_trace(mj, model, *, load_N: float, steps: int = 100, settle_steps: int = 50):
    """Return time, tangential displacement and jaw normals in SI units.

    Fresh state for each trial; constant world-Y force, no artificial attachment.
    """
    if not isfinite(load_N):
        raise ValueError("invalid tangential load")
    if type(steps) is not int or steps <= 0 or type(settle_steps) is not int or settle_steps < 0:
        raise ValueError("invalid step count")
    import numpy as np
    body = mj.mj_name2id(model, mj.mjtObj.mjOBJ_BODY, "free_needle")
    if body <= 0:
        raise ValueError("missing free needle")
    data = mj.MjData(model)
    for _ in range(settle_steps):
        mj.mj_step(model, data)
    mj.mj_forward(model, data)
    origin = float(data.xpos[body, 1])
    start = float(data.time)
    trace = []
    for _ in range(steps):
        data.xfrc_applied[body, 1] = load_N
        mj.mj_step(model, data)
        mj.mj_forward(model, data)
        trace.append((float(data.time)-start, float(data.xpos[body, 1])-origin,
                      *contact_normals(mj, model, data)))
    result = np.asarray(trace)
    if not np.isfinite(result).all():
        raise ValueError("nonfinite retention trace")
    return result


def matched_retention(mj, *, load_N: float, friction: float = .5, steps: int = 100, settle_steps: int = 50):
    """Compare overlap and clearance with identical synthetic loading protocols."""
    import numpy as np
    traces = {}
    metrics = {}
    for name, gap in (("overlap", .0018), ("clearance", .004)):
        model = mj.MjModel.from_xml_string(build_fixture(jaw_half_gap_m=gap, friction=friction))
        trace = retention_trace(mj, model, load_N=load_N, steps=steps, settle_steps=settle_steps)
        traces[name] = trace
        metrics[name] = dict(peak_abs_displacement_m=float(np.max(np.abs(trace[:, 1]))),
                             bilateral_contact_fraction=float(np.mean(np.all(trace[:, 2:] > 0, axis=1))))
    if not np.array_equal(traces["overlap"][:, 0], traces["clearance"][:, 0]):
        raise ValueError("unmatched trial timebase")
    return traces, metrics


def retention_sweep(mj, *, loads_N=(-.01, 0., .01), frictions=(0., .5, 1.), steps=10, settle_steps=50):
    """Return matched descriptive metrics for each unique friction/load pair."""
    loads, coefficients = tuple(loads_N), tuple(frictions)
    if not loads or not coefficients or any(not isfinite(x) for x in loads):
        raise ValueError("invalid sweep loads")
    if any(not isfinite(x) or x < 0 for x in coefficients):
        raise ValueError("invalid sweep friction")
    if len(set(loads)) != len(loads) or len(set(coefficients)) != len(coefficients):
        raise ValueError("duplicate sweep condition")
    rows = []
    for friction in coefficients:
        for load in loads:
            _, metrics = matched_retention(mj, load_N=load, friction=friction,
                                           steps=steps, settle_steps=settle_steps)
            rows.append(dict(load_N=load, friction=friction, steps=steps,
                             settle_steps=settle_steps, **metrics))
    return rows

def build_actuated_fixture(*, initial_half_gap_m=.004, travel_m=.0022, friction=.5):
    """Independent symmetric position-actuated jaws; SI units, no needle weld."""
    if not all(isfinite(v) for v in (initial_half_gap_m, travel_m, friction)):
        raise ValueError("nonfinite actuator fixture parameter")
    if not 0 < travel_m < initial_half_gap_m or friction < 0:
        raise ValueError("invalid actuator fixture parameter")
    x = initial_half_gap_m + .002
    jaws = []
    actuators = []
    for name, sign in (("left", -1), ("right", 1)):
        jaws.append(f"""<body name="{name}_carrier" pos="{sign*x} 0 0">
          <joint name="{name}_closure" type="slide" axis="{-sign} 0 0"
                 limited="true" range="0 {travel_m}" damping=".1"/>
          <geom name="{name}_jaw" type="box" size=".002 .01 .01"
                mass=".02" friction="{friction} .005 .0001"/>
        </body>""")
        actuators.append(f"""<position name="{name}_drive" joint="{name}_closure"
            kp="100" ctrllimited="true" ctrlrange="0 {travel_m}"
            forcelimited="true" forcerange="-1 1"/>""")
    return f"""<mujoco model="synthetic_actuated_pinch">
      <option timestep=".002" gravity="0 0 0"/>
      <worldbody>
        {''.join(jaws)}
        <body name="free_needle"><freejoint/>
          <geom name="needle" type="capsule" size=".002 .006"
                mass=".002" friction="{friction} .005 .0001"/>
        </body>
      </worldbody>
      <actuator>{''.join(actuators)}</actuator>
    </mujoco>"""


def actuated_retention_trace(mj, model, *, close: bool, load_N: float,
                             closure_steps: int = 250, load_steps: int = 10, unload_steps: int = 0, frame_callback=None):
    """Fresh-state closure then signed world-Y loading; return seven SI channels.

    Columns: time_s, left_travel_m, right_travel_m, needle_y_m (relative
    to initial position), left_normal_N, right_normal_N, applied_load_N.
    No attachment or retention acceptance threshold is imposed.
    """
    if type(close) is not bool or not isfinite(load_N):
        raise ValueError("invalid actuated trial command")
    if (any(type(n) is not int or n <= 0 for n in (closure_steps, load_steps))
            or type(unload_steps) is not int or unload_steps < 0):
        raise ValueError("invalid actuated trial step count")
    import numpy as np
    body = mj.mj_name2id(model, mj.mjtObj.mjOBJ_BODY, "free_needle")
    drives = [mj.mj_name2id(model, mj.mjtObj.mjOBJ_ACTUATOR, n+"_drive")
              for n in ("left", "right")]
    joints = [mj.mj_name2id(model, mj.mjtObj.mjOBJ_JOINT, n+"_closure")
              for n in ("left", "right")]
    if body <= 0 or min(drives+joints) < 0:
        raise ValueError("missing actuated fixture components")
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    origin = float(data.xpos[body, 1])
    for drive in drives:
        data.ctrl[drive] = model.actuator_ctrlrange[drive, int(close)]
    rows = []
    for k in range(closure_steps + load_steps + unload_steps):
        applied = load_N if closure_steps <= k < closure_steps + load_steps else 0.
        data.xfrc_applied[body, 1] = applied
        mj.mj_step(model, data)
        mj.mj_forward(model, data)
        if frame_callback is not None:
            frame_callback(k, model, data)
        rows.append((float(data.time),
                     *(float(data.qpos[model.jnt_qposadr[j]]) for j in joints),
                     float(data.xpos[body, 1])-origin,
                     *contact_normals(mj, model, data), applied))
    result = np.asarray(rows)
    if not np.isfinite(result).all():
        raise ValueError("nonfinite actuated retention trace")
    return result


def actuated_loaded_metrics(trace, *, closure_steps, load_N, timestep_s=.002):
    """Describe loaded-phase motion relative to the last closure sample."""
    import numpy as np
    a = np.asarray(trace, dtype=float)
    if (type(closure_steps) is not int or closure_steps < 1 or
            a.ndim != 2 or a.shape[1] != 7 or len(a) <= closure_steps or
            not np.isfinite(a).all() or not isfinite(load_N) or
            not isfinite(timestep_s) or timestep_s <= 0):
        raise ValueError("invalid loaded trace")
    if (not np.allclose(a[:, 0], timestep_s*np.arange(1, len(a)+1), rtol=0, atol=1e-10)
            or np.any(a[:, 4:6] < 0) or np.any(a[:closure_steps, 6] != 0)
            or np.any(a[closure_steps:, 6] != load_N)):
        raise ValueError("invalid loaded protocol")
    loaded = a[closure_steps:]
    delta = loaded[:, 3] - a[closure_steps-1, 3]
    return dict(peak_abs_slip_m=float(np.max(np.abs(delta))),
                final_signed_slip_m=float(delta[-1]),
                bilateral_contact_fraction=float(np.mean(np.all(loaded[:, 4:6] > 0, axis=1))),
                mean_normal_asymmetry_N=float(np.mean(np.abs(loaded[:, 4]-loaded[:, 5]))))


def matched_actuated_retention(mj, *, load_N, friction=.5, closure_steps=250, load_steps=10):
    """Compare independent open and closed trials under identical loading."""
    model = mj.MjModel.from_xml_string(build_actuated_fixture(friction=friction))
    traces = {name: actuated_retention_trace(mj, model, close=close, load_N=load_N,
              closure_steps=closure_steps, load_steps=load_steps)
              for name, close in (("open", False), ("closed", True))}
    metrics = {name: actuated_loaded_metrics(trace, closure_steps=closure_steps,
               load_N=load_N, timestep_s=model.opt.timestep)
               for name, trace in traces.items()}
    return traces, metrics


def actuated_unload_metrics(trace, *, closure_steps, load_steps, load_N, timestep_s=.002):
    """Measure residual slip after external force removal, with jaws held commanded."""
    import numpy as np
    a = np.asarray(trace, dtype=float)
    if (type(closure_steps) is not int or closure_steps < 1 or
            type(load_steps) is not int or load_steps < 1 or
            a.ndim != 2 or a.shape[1] != 7 or len(a) <= closure_steps + load_steps):
        raise ValueError("invalid unload trace")
    end = closure_steps + load_steps
    metrics = actuated_loaded_metrics(a[:end], closure_steps=closure_steps,
                                      load_N=load_N, timestep_s=timestep_s)
    tail = a[end:]
    if (not np.isfinite(tail).all() or np.any(tail[:, 4:6] < 0)
            or np.any(tail[:, 6] != 0)
            or not np.allclose(tail[:, 0], timestep_s*np.arange(end+1, len(a)+1),
                               rtol=0, atol=1e-10)):
        raise ValueError("invalid unload protocol")
    residual = tail[:, 3] - a[closure_steps-1, 3]
    return dict(**metrics, residual_signed_slip_m=float(residual[-1]),
                unload_peak_abs_slip_m=float(np.max(np.abs(residual))),
                unload_bilateral_contact_fraction=float(np.mean(np.all(tail[:, 4:6] > 0, axis=1))))


def matched_actuated_unloading(mj, *, load_N, friction=.5, closure_steps=250,
                               load_steps=10, unload_steps=5, frame_callback=None):
    """Compare independent open/closed trials through force removal."""
    import numpy as np
    if type(unload_steps) is not int or unload_steps < 1:
        raise ValueError("positive unloading duration required")
    model = mj.MjModel.from_xml_string(build_actuated_fixture(friction=friction))
    traces = {name: actuated_retention_trace(
        mj, model, close=close, load_N=load_N, closure_steps=closure_steps,
        load_steps=load_steps, unload_steps=unload_steps,
        frame_callback=None if frame_callback is None else
        lambda k, m, d: frame_callback(name, k, m, d))
        for name, close in (("open", False), ("closed", True))}
    expected = closure_steps + load_steps + unload_steps
    if any(t.shape != (expected, 7) for t in traces.values()):
        raise ValueError("unmatched trial length")
    if not np.array_equal(traces["open"][:, 0], traces["closed"][:, 0]):
        raise ValueError("unmatched trial timebase")
    metrics = {name: actuated_unload_metrics(
        trace, closure_steps=closure_steps, load_steps=load_steps,
        load_N=load_N, timestep_s=model.opt.timestep)
        for name, trace in traces.items()}
    return traces, metrics


def export_actuated_unloading(traces, *, source_sha, load_N, friction,
                              closure_steps, load_steps, unload_steps,
                              timestep_s=.002):
    """Return deterministic CSV and JSON strings from validated matched traces.

    Source SHA is caller-supplied provenance, not independently authenticated.
    Phase labels use sample indices, including for zero-load controls.
    """
    import csv
    import io
    import json
    import re
    import numpy as np
    if not isinstance(source_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", source_sha):
        raise ValueError("full source SHA required")
    if not isfinite(friction) or friction < 0:
        raise ValueError("invalid friction")
    if any(type(n) is not int or n < 1 for n in
           (closure_steps, load_steps, unload_steps)):
        raise ValueError("invalid phase duration")
    if set(traces) != {"open", "closed"}:
        raise ValueError("matched open and closed traces required")
    total = closure_steps + load_steps + unload_steps
    arrays = {name: np.asarray(traces[name], dtype=float)
              for name in ("open", "closed")}
    if any(a.shape != (total, 7) for a in arrays.values()):
        raise ValueError("unmatched trial length")
    if not np.array_equal(arrays["open"][:, 0], arrays["closed"][:, 0]):
        raise ValueError("unmatched trial timebase")
    metrics = {name: actuated_unload_metrics(
        a, closure_steps=closure_steps, load_steps=load_steps,
        load_N=load_N, timestep_s=timestep_s) for name, a in arrays.items()}
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("source_sha", "trial", "phase", "sample_index", "time_s",
                     "left_travel_m", "right_travel_m", "needle_y_m",
                     "left_normal_N", "right_normal_N", "applied_load_N"))
    for name, a in arrays.items():
        for i, row in enumerate(a):
            phase = ("closure" if i < closure_steps else
                     "loading" if i < closure_steps + load_steps else "unloading")
            writer.writerow((source_sha, name, phase, i, *map(float, row)))
    summary = dict(schema_version=1, source_sha=source_sha, load_N=float(load_N),
                   friction=float(friction), timestep_s=float(timestep_s),
                   closure_steps=closure_steps, load_steps=load_steps,
                   unload_steps=unload_steps, metrics=metrics)
    return stream.getvalue(), json.dumps(summary, sort_keys=True, allow_nan=False) + "\n"
