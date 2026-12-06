"""Receding-horizon dual-arm reference governor for offline MuJoCo research.

Predicts candidate references with the same torque-limited simulated dynamics as
the plant. Discrete AABB clearance is a conservative separation bound, not a
continuous-time or clinical safety guarantee.
"""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from surgiguard.articulated_wrist import HOME
from surgiguard.dual_articulated import NAMES, setup, home, step, command, clearance, cross_contacts

MODES = ("unassisted", "predictive")
SCALES = (1., .75, .5, .25, 0.)
MARGIN = .010
CONTROL_STEPS = 10
HORIZON_STEPS = 100
PREDICT_SAMPLE_STEPS = 10
HOME_PAIR = np.tile(HOME, 2)


def candidates(desired):
    """Attenuate only closing yaw; last candidate retreats to nominal home."""
    desired = np.asarray(desired, dtype=float)
    if desired.shape != (14,) or not np.isfinite(desired).all():
        raise ValueError("invalid desired reference")
    for scale in SCALES:
        q = desired.copy()
        q[[0, 7]] *= scale
        yield scale, q
    yield -1., HOME_PAIR.copy()


def choose_candidate(options, margin=MARGIN):
    """First feasible candidate, else the least-bad prediction; flag unresolved."""
    if not np.isfinite(margin) or margin < 0:
        raise ValueError("invalid margin")
    best = None
    for scale, q, gap in options:
        if not np.isfinite(gap):
            raise ValueError("nonfinite predicted gap")
        if gap >= margin:
            return scale, q, gap, False
        if best is None or gap > best[2]:
            best = (scale, q, gap, True)
    if best is None:
        raise ValueError("empty candidates")
    return best


def predicted_gap(mj, m, live, scratch, groups, q, steps=HORIZON_STEPS):
    """Roll out a held candidate from measured state, without mutating plant."""
    mj.mj_resetData(m, scratch)
    scratch.qpos[:] = live.qpos
    scratch.qvel[:] = live.qvel
    scratch.time = live.time
    scratch.ctrl[:] = live.ctrl
    scratch.qacc_warmstart[:] = live.qacc_warmstart
    mj.mj_forward(m, scratch)
    # Include measured starting gap; never mislabel an already-overlapping
    # state as feasible just because a later predicted state recovers.
    worst = clearance(mj, m, scratch, groups)
    for k in range(steps):
        step(mj, m, scratch, q)
        if (k + 1) % PREDICT_SAMPLE_STEPS == 0 or k + 1 == steps:
            worst = min(worst, clearance(mj, m, scratch, groups))
    return float(worst)


def govern(mj, m, live, scratch, groups, desired, margin=MARGIN):
    options = ((scale, q, predicted_gap(mj, m, live, scratch, groups, q))
               for scale, q in candidates(desired))
    return choose_candidate(options, margin)


def desired_at(t, fixture):
    """Two deterministic fixtures with matched commands between controllers."""
    q = command(t, False)
    if fixture == "offset":
        q[1], q[8] = .06*np.sin(2*np.pi*t/4), -.04*np.sin(2*np.pi*t/4)
        q[2] -= .004
    elif fixture != "symmetric":
        raise ValueError("unknown fixture")
    return q


def experiment(fixture="symmetric", frame=None, duration=4.):
    mj, m, groups = setup()
    states = [home(mj, m), home(mj, m)]
    scratch = mj.MjData(m)
    rows = [[], []]
    held = [HOME_PAIR.copy(), HOME_PAIR.copy()]
    decisions = [(1., 0., False), (1., 0., False)]
    for k in range(round(duration / m.opt.timestep)):
        for i, d in enumerate(states):
            desired = desired_at(d.time + m.opt.timestep, fixture)
            if k % CONTROL_STEPS == 0:
                if i:
                    scale, q, gap, unresolved = govern(mj, m, d, scratch, groups, desired)
                else:
                    scale, q, unresolved = 1., desired, False
                    gap = predicted_gap(mj, m, d, scratch, groups, q)
                held[i] = q
                decisions[i] = (scale, gap, unresolved)
            step(mj, m, d, held[i])
            n, force = cross_contacts(mj, m, d, groups)
            scale, gap, unresolved = decisions[i]
            rows[i].append([d.time, n, force, clearance(mj, m, d, groups),
                            scale, gap, float(unresolved), *desired, *held[i], *d.qpos])
        if frame is not None and k % 20 == 19:
            frame(m, states, [r[-1] for r in rows])
    return np.asarray(rows)


def summarize(rows):
    x = np.asarray(rows)
    if x.ndim != 3 or x.shape[0] != 2 or x.shape[2] != 49 or not x.shape[1] or not np.isfinite(x).all():
        raise ValueError("invalid paired telemetry")
    result = {}
    for mode, r in zip(MODES, x):
        err = r[:, 7:21] - r[:, 35:49]
        result[mode] = {
            "samples": len(r), "contact_samples": int(np.count_nonzero(r[:, 1])),
            "peak_contact_force_n": float(r[:, 2].max()),
            "minimum_aabb_gap_mm": float(1000*r[:, 3].min()),
            "below_margin_samples": int(np.count_nonzero(r[:, 3] < MARGIN)),
            "intervention_samples": int(np.count_nonzero(r[:, 4] != 1)),
            "unresolved_samples": int(np.count_nonzero(r[:, 6])),
            "desired_joint_rmse": np.sqrt(np.mean(err**2, axis=0)).tolist(),
            "yaw_rmse_rad": float(np.sqrt(np.mean(err[:, [0, 7]]**2))),
            "insertion_rmse_mm": float(1000*np.sqrt(np.mean(err[:, [2, 9]]**2))),
        }
    return result


def render_experiment(path):
    import mujoco as mj
    from PIL import Image, ImageDraw, ImageFont
    width, height = 640, 480
    camera = mj.MjvCamera()
    mj.mjv_defaultCamera(camera)
    camera.lookat[:] = [0, 0, .04]
    camera.distance, camera.azimuth, camera.elevation = .58, 90, -15
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo",
                             "-pix_fmt", "rgb24", "-s", f"{2*width}x{height}", "-r", "25",
                             "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                             "-movflags", "+faststart", str(path)], stdin=subprocess.PIPE)
    renderer = None
    try:
        def frame(m, states, latest):
            nonlocal renderer
            if renderer is None:
                renderer = mj.Renderer(m, height=height, width=width)
            canvas = Image.new("RGB", (2*width, height))
            for i, d in enumerate(states):
                r = latest[i]
                renderer.update_scene(d, camera=camera)
                panel = Image.fromarray(renderer.render())
                draw = ImageDraw.Draw(panel)
                draw.rectangle((0, 0, width, 94), fill=(16, 24, 36))
                font = ImageFont.load_default(size=17)
                draw.text((10, 7), f"v0.18 | {MODES[i].upper()} | t={r[0]:.2f}s", fill="white", font=font)
                draw.text((10, 29), f"contacts={int(r[1])} | force={r[2]:.2f} N | gap={1000*r[3]:.1f} mm", fill="white", font=font)
                draw.text((10, 51), f"reference scale={r[4]:.2f} | predicted min={1000*r[5]:.1f} mm", fill="white", font=font)
                draw.text((10, 73), "UNRESOLVED" if r[6] else "sampled forecast | synthetic", fill="orange" if r[6] else "white", font=font)
                canvas.paste(panel, (i*width, 0))
            proc.stdin.write(canvas.tobytes())
        rows = experiment(frame=frame)
    finally:
        if renderer is not None:
            renderer.close()
        proc.stdin.close()
        status = proc.wait()
    if status or not path.exists() or not path.stat().st_size:
        raise RuntimeError("video encoding failed")
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--no-video", action="store_true")
    args = p.parse_args()
    out = Path("results/predictive_dual")
    media = Path("media/predictive_dual")
    out.mkdir(parents=True, exist_ok=True)
    media.mkdir(parents=True, exist_ok=True)
    header = ["time_s", "cross_contacts", "peak_force_n", "aabb_gap_m", "yaw_scale",
              "predicted_min_gap_m", "unresolved"] + [f"{p}_{n}" for p in ("desired", "applied", "position") for n in NAMES]
    result = {}
    for fixture in ("symmetric", "offset"):
        rows = (render_experiment(media/"v0.18.0_predictive_dual.mp4")
                if fixture == "symmetric" and not args.no_video else experiment(fixture))
        result[fixture] = summarize(rows)
        for mode, r in zip(MODES, rows):
            np.savetxt(out/f"{fixture}_{mode}.csv", r, delimiter=",", header=",".join(header), comments="")
    payload = {"margin_mm": 1000*MARGIN, "control_period_ms": 20,
               "prediction_horizon_ms": 200, "forecast_sample_ms": 20,
               "fixtures": result, "scope": "synthetic sampled prediction only"}
    (out/"summary.json").write_text(json.dumps(payload, indent=2)+"\n")
    print(json.dumps(payload))


if __name__ == "__main__":
    main()
