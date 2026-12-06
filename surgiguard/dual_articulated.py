"""Synthetic paired dual-arm articulated contact experiment; offline only."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from surgiguard.articulated_wrist import HOME, JOINTS, KP, KD

MODEL = Path("models/dual_articulated.xml")
NAMES = tuple(f"{arm}_{j}" for arm in ("a", "b") for j in JOINTS)
PAIR_NAMES = ("crossing", "separated")


def command(t, separated):
    """Same insertion, wrist and jaw motion; only proximal yaw differs."""
    phase = 2 * np.pi * t / 4
    envelope = (1 - np.cos(phase)) / 2
    a, b = HOME.copy(), HOME.copy()
    a[0] = (.22 if separated else .65) * envelope
    b[0] = -a[0]
    a[2] = b[2] = .105 + .043 * envelope
    a[3] = b[3] = .12 * np.sin(phase)
    a[4] = .12 * np.sin(phase)
    b[4] = -a[4]
    a[5:] = b[5:] = .15 + .20 * envelope
    return np.r_[a, b]


def setup():
    import mujoco as mj
    m = mj.MjModel.from_xml_path(str(MODEL))
    if (m.nq, m.nv, m.nu) != (14, 14, 14):
        raise ValueError("unexpected dual-arm coordinate count")
    ids = [mj.mj_name2id(m, mj.mjtObj.mjOBJ_JOINT, n) for n in NAMES]
    if ids != list(range(14)) or not np.array_equal(m.actuator_trnid[:, 0], ids):
        raise ValueError("invalid joint/motor mapping")
    if not np.array_equal(m.jnt_qposadr, np.arange(14)) or not np.array_equal(m.jnt_dofadr, np.arange(14)):
        raise ValueError("invalid coordinate mapping")
    for i, n in enumerate(NAMES):
        if mj.mj_name2id(m, mj.mjtObj.mjOBJ_ACTUATOR, n + "_motor") != i:
            raise ValueError("invalid named motor mapping")
    groups = tuple([i for i in range(m.ngeom)
                    if (mj.mj_id2name(m, mj.mjtObj.mjOBJ_GEOM, i) or "").startswith(p + "_")]
                   for p in ("a", "b"))
    if not all(groups) or sum(map(len, groups)) != m.ngeom:
        raise ValueError("unclassified collision geometry")
    return mj, m, groups


def home(mj, m):
    d = mj.MjData(m)
    mj.mj_resetDataKeyframe(m, d, 0)
    mj.mj_forward(m, d)
    return d


def step(mj, m, d, q):
    q = np.asarray(q, dtype=float)
    if q.shape != (14,) or not np.isfinite(q).all() or np.any(q < m.jnt_range[:, 0]) or np.any(q > m.jnt_range[:, 1]):
        raise ValueError("invalid dual-arm target")
    mj.mj_forward(m, d)
    effort = d.qfrc_bias - d.qfrc_passive + np.tile(KP, 2)*(q-d.qpos) - np.tile(KD, 2)*d.qvel
    d.ctrl[:] = np.clip(effort, m.actuator_ctrlrange[:, 0], m.actuator_ctrlrange[:, 1])
    mj.mj_step(m, d)
    mj.mj_forward(m, d)
    if not all(np.isfinite(x).all() for x in (d.qpos, d.qvel, d.xpos, d.site_xpos, d.actuator_force)):
        raise RuntimeError("nonfinite physics state")


def cross_contacts(mj, m, d, groups):
    a, b = map(set, groups)
    count, peak = 0, 0.
    wrench = np.zeros(6)
    for i in range(d.ncon):
        c = d.contact[i]
        g, h = int(c.geom1), int(c.geom2)
        if (g in a and h in b) or (g in b and h in a):
            count += 1
            if c.efc_address >= 0:
                mj.mj_contactForce(m, d, i, wrench)
                peak = max(peak, float(np.linalg.norm(wrench[:3])))
    return count, peak


def primitive_half_extent(kind, size, rotation):
    """World AABB half extent for the three original convex primitives."""
    size = np.asarray(size, dtype=float)
    rotation = np.asarray(rotation, dtype=float).reshape(3, 3)
    if not np.isfinite(size).all() or not np.isfinite(rotation).all() or np.any(size < 0):
        raise ValueError("invalid primitive geometry")
    axis = np.abs(rotation[:, 2])
    if kind == "box":
        return np.abs(rotation) @ size
    if kind == "capsule":
        return size[0] + size[1] * axis
    if kind == "cylinder":
        return size[0] * np.sqrt(np.maximum(0., 1. - axis**2)) + size[1] * axis
    raise ValueError("unsupported clearance primitive: " + str(kind))


def aabb_pair_gaps(centers_a, extents_a, centers_b, extents_b):
    """Positive separation lower bound, or nonpositive AABB overlap proxy."""
    ca, ea, cb, eb = map(lambda x: np.asarray(x, dtype=float),
                         (centers_a, extents_a, centers_b, extents_b))
    if any(x.ndim != 2 or x.shape[1] != 3 or not len(x) or not np.isfinite(x).all()
           for x in (ca, ea, cb, eb)) or ca.shape != ea.shape or cb.shape != eb.shape:
        raise ValueError("invalid AABB arrays")
    if np.any(ea < 0) or np.any(eb < 0):
        raise ValueError("negative half extent")
    delta = np.abs(ca[:, None, :] - cb[None, :, :]) - ea[:, None, :] - eb[None, :, :]
    separation = np.linalg.norm(np.maximum(delta, 0.), axis=2)
    return np.where(np.any(delta > 0., axis=2), separation, np.max(delta, axis=2))


def clearance(mj, m, d, groups):
    """Full cross-arm AABB gap; no exact penetration or swept-volume claim."""
    kinds = {int(mj.mjtGeom.mjGEOM_BOX): "box",
             int(mj.mjtGeom.mjGEOM_CAPSULE): "capsule",
             int(mj.mjtGeom.mjGEOM_CYLINDER): "cylinder"}
    extents = np.asarray([primitive_half_extent(kinds[int(m.geom_type[i])],
                         m.geom_size[i], d.geom_xmat[i]) for i in range(m.ngeom)])
    a, b = map(np.asarray, groups)
    return float(np.min(aabb_pair_gaps(d.geom_xpos[a], extents[a],
                                      d.geom_xpos[b], extents[b])))


def experiment(frame=None):
    mj, m, groups = setup()
    states = [home(mj, m), home(mj, m)]
    rows = [[], []]
    for k in range(round(4 / m.opt.timestep)):
        for i, d in enumerate(states):
            q = command(d.time + m.opt.timestep, i == 1)
            step(mj, m, d, q)
            n, force = cross_contacts(mj, m, d, groups)
            rows[i].append([d.time, n, force, *q, *d.qpos, clearance(mj, m, d, groups)])
        if k % 20 == 19 and frame is not None:
            frame(m, states, [r[-1] for r in rows],
                  [r[-1][-1] for r in rows])
    return np.asarray(rows)


def summarize(rows):
    x = np.asarray(rows)
    if x.ndim != 3 or x.shape[0] != 2 or x.shape[2] != 32 or not np.isfinite(x).all():
        raise ValueError("invalid paired telemetry")
    return {name: {"samples": len(r), "contact_samples": int(np.count_nonzero(r[:, 1])),
                   "peak_contact_force_n": float(r[:, 2].max()),
                   "min_aabb_gap_mm": float(1000*r[:, 31].min()),
                   "aabb_overlap_samples": int(np.count_nonzero(r[:, 31] <= 0.)),
                   "joint_rmse": np.sqrt(np.mean((r[:, 3:17]-r[:, 17:31])**2, axis=0)).tolist()}
            for name, r in zip(PAIR_NAMES, x)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--no-video", action="store_true")
    args = p.parse_args()
    out = Path("results/dual_articulated")
    media = Path("media/dual_articulated")
    out.mkdir(parents=True, exist_ok=True)
    media.mkdir(parents=True, exist_ok=True)
    if args.no_video:
        rows = experiment()
    else:
        import mujoco as mj
        from PIL import Image, ImageDraw, ImageFont
        width, height = 640, 480
        camera = mj.MjvCamera()
        mj.mjv_defaultCamera(camera)
        camera.lookat[:] = [0, 0, .04]
        camera.distance = .58
        camera.azimuth = 90
        camera.elevation = -15
        video = media / "v0.17.1_dual_articulated.mp4"
        proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo",
                                 "-pix_fmt", "rgb24", "-s", f"{2*width}x{height}", "-r", "25",
                                 "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                                 "-movflags", "+faststart", str(video)], stdin=subprocess.PIPE)
        renderer = None
        try:
            def frame(m, states, latest, distances):
                nonlocal renderer
                if renderer is None:
                    renderer = mj.Renderer(m, height=height, width=width)
                canvas = Image.new("RGB", (2*width, height))
                for i, d in enumerate(states):
                    renderer.update_scene(d, camera=camera)
                    panel = Image.fromarray(renderer.render())
                    draw = ImageDraw.Draw(panel)
                    draw.rectangle((0, 0, width, 74), fill=(16, 24, 36))
                    font = ImageFont.load_default(size=17)
                    draw.text((10, 8), f"{PAIR_NAMES[i].upper()} | native MuJoCo | t={d.time:.2f}s", fill="white", font=font)
                    draw.text((10, 30), f"contacts={int(latest[i][1])} | peak force={latest[i][2]:.2f} N", fill="white", font=font)
                    draw.text((10, 51), f"AABB gap bound / overlap={1000*distances[i]:.1f} mm", fill="white", font=font)
                    canvas.paste(panel, (i*width, 0))
                proc.stdin.write(canvas.tobytes())
            rows = experiment(frame)
        finally:
            if renderer is not None:
                renderer.close()
            proc.stdin.close()
            status = proc.wait()
        if status or not video.exists() or video.stat().st_size == 0:
            raise RuntimeError("video encoding failed")
    header = ["time_s", "cross_contacts", "peak_contact_force_n"] + [f"{p}_{n}" for p in ("target", "position") for n in NAMES] + ["aabb_gap_m"]
    for name, r in zip(PAIR_NAMES, rows):
        np.savetxt(out/f"{name}.csv", r, delimiter=",", header=",".join(header), comments="")
    summary = summarize(rows)
    (out/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
