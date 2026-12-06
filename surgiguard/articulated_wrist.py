"""Original synthetic single-arm wrist/gripper experiment; simulation only."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

JOINTS = ("yaw", "pitch", "insertion", "wrist_pitch", "wrist_yaw", "jaw_right", "jaw_left")
HOME = np.array([0., 0., .105, 0., 0., .15, .15])
KP = np.array([1.5, 1.5, 65., .12, .12, .035, .035])
KD = np.array([.15, .15, 7., .009, .009, .003, .003])
MODEL = Path("models/articulated_wrist.xml")


def target(t):
    phase = 2 * np.pi * t / 4
    opening = .15 + .30 * (1 - np.cos(phase)) / 2
    return np.array([.20*np.sin(phase), .13*np.sin(phase), .105+.008*np.sin(phase),
                     .48*np.sin(phase), .38*np.sin(2*phase), opening, opening])


def setup():
    import mujoco as mj
    m = mj.MjModel.from_xml_path(str(MODEL))
    d = mj.MjData(m)
    ids = [mj.mj_name2id(m, mj.mjtObj.mjOBJ_JOINT, name) for name in JOINTS]
    if (m.nq, m.nv, m.nu) != (7, 7, 7) or ids != list(range(7)):
        raise ValueError("unexpected joint layout")
    if not np.array_equal(m.actuator_trnid[:, 0], ids) or not np.allclose(m.actuator_gear[:, 0], 1):
        raise ValueError("unexpected motor mapping")
    if not np.array_equal(m.jnt_qposadr, np.arange(7)) or not np.array_equal(m.jnt_dofadr, np.arange(7)):
        raise ValueError("unexpected coordinates")
    mj.mj_resetDataKeyframe(m, d, 0)
    mj.mj_forward(m, d)
    return mj, m, d


def advance(mj, m, d, command):
    command = np.asarray(command, dtype=float)
    if command.shape != (7,) or not np.isfinite(command).all():
        raise ValueError("invalid target")
    if np.any(command < m.jnt_range[:, 0]) or np.any(command > m.jnt_range[:, 1]):
        raise ValueError("target outside joint range")
    mj.mj_forward(m, d)
    raw = d.qfrc_bias - d.qfrc_passive + KP*(command-d.qpos) - KD*d.qvel
    d.ctrl[:] = np.clip(raw, m.actuator_ctrlrange[:, 0], m.actuator_ctrlrange[:, 1])
    mj.mj_step(m, d)
    mj.mj_forward(m, d)
    if not all(np.isfinite(x).all() for x in (d.qpos, d.qvel, d.xpos, d.site_xpos, d.actuator_force)):
        raise RuntimeError("nonfinite physics state")


def experiment(frame=None):
    mj, m, d = setup()
    sites = [mj.mj_name2id(m, mj.mjtObj.mjOBJ_SITE, n) for n in ("jaw_right_tip", "jaw_left_tip")]
    rows = []
    for k in range(round(4 / m.opt.timestep)):
        command = target(d.time + m.opt.timestep)
        advance(mj, m, d, command)
        gap = np.linalg.norm(d.site_xpos[sites[0]] - d.site_xpos[sites[1]])
        rows.append([d.time, *command, *d.qpos, *d.qvel, *d.actuator_force, gap])
        if frame is not None and k % 20 == 19:
            frame(m, d, gap)
    return np.asarray(rows)


def summarize(x):
    x = np.asarray(x)
    if x.ndim != 2 or x.shape[1] != 30 or not len(x) or not np.isfinite(x).all():
        raise ValueError("invalid telemetry")
    return {"samples": len(x), "duration_s": float(x[-1, 0]),
            "joint_rmse": np.sqrt(np.mean((x[:, 1:8]-x[:, 8:15])**2, axis=0)).tolist(),
            "wrist_range_rad": np.ptp(x[:, 11:13], axis=0).tolist(),
            "jaw_gap_mm": [float(x[:, -1].min()*1000), float(x[:, -1].max()*1000)],
            "peak_abs_actuator_force": np.max(np.abs(x[:, 22:29]), axis=0).tolist(),
            "joint_order": list(JOINTS), "source": "synthetic native MuJoCo; no clinical validation"}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--no-video", action="store_true")
    args = p.parse_args()
    out = Path("results/articulated_wrist")
    media = Path("media/articulated_wrist")
    out.mkdir(parents=True, exist_ok=True)
    media.mkdir(parents=True, exist_ok=True)
    if args.no_video:
        x = experiment()
    else:
        import mujoco as mj
        from PIL import Image, ImageDraw, ImageFont
        width, height = 800, 600
        camera = mj.MjvCamera()
        mj.mjv_defaultCamera(camera)
        camera.lookat[:] = [0, 0, .045]
        camera.distance = .40
        camera.azimuth = 135
        camera.elevation = -18
        video = media / "v0.16.0_articulated_wrist.mp4"
        proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo",
                                 "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", "25",
                                 "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                                 "-movflags", "+faststart", str(video)], stdin=subprocess.PIPE)
        renderer = None
        try:
            def frame(m, d, gap):
                nonlocal renderer
                if renderer is None:
                    renderer = mj.Renderer(m, height=height, width=width)
                renderer.update_scene(d, camera=camera)
                im = Image.fromarray(renderer.render())
                draw = ImageDraw.Draw(im)
                draw.rectangle((0, 0, width, 75), fill=(16, 24, 36))
                font = ImageFont.load_default(size=20)
                draw.text((14, 10), "SurgiGuard v0.16 | native MuJoCo | synthetic prototype", fill="white", font=font)
                draw.text((14, 40), f"t={d.time:.2f}s | wrist={d.qpos[3]:+.2f}, {d.qpos[4]:+.2f} rad | jaw gap={1000*gap:.1f} mm", fill="white", font=font)
                proc.stdin.write(im.tobytes())
            x = experiment(frame)
        finally:
            if renderer is not None:
                renderer.close()
            proc.stdin.close()
            status = proc.wait()
        if status or not video.exists() or video.stat().st_size == 0:
            raise RuntimeError("video encoding failed")
    header = ["time_s"] + [f"{p}_{j}" for p in ("target", "position", "velocity", "force") for j in JOINTS] + ["jaw_gap_m"]
    np.savetxt(out/"motion.csv", x, delimiter=",", header=",".join(header), comments="")
    summary = summarize(x)
    (out/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
