"""Run a synthetic matched needle unloading experiment (no clinical claims)."""
import argparse
from pathlib import Path
from math import isfinite
import re

from .needle_grasp_fixture import matched_actuated_unloading, export_actuated_unloading


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--load-N", type=float, default=.01)
    parser.add_argument("--friction", type=float, default=.5)
    parser.add_argument("--closure-steps", type=int, default=250)
    parser.add_argument("--load-steps", type=int, default=10)
    parser.add_argument("--unload-steps", type=int, default=5)
    parser.add_argument("--video", action="store_true", help="render native paired MP4 (requires imageio and GL)")
    args = parser.parse_args(argv)
    if (not re.fullmatch(r"[0-9a-f]{40}", args.source_sha)
            or not isfinite(args.load_N) or not isfinite(args.friction)
            or args.friction < 0 or min(args.closure_steps, args.load_steps,
                                       args.unload_steps) < 1):
        parser.error("invalid source SHA or experiment protocol")
    if args.output.exists():
        parser.error("output directory already exists")
    import mujoco
    protocol = dict(load_N=args.load_N, friction=args.friction,
                    closure_steps=args.closure_steps, load_steps=args.load_steps,
                    unload_steps=args.unload_steps)
    frames = {"open": [], "closed": []}
    renderer = None
    def capture(name, k, model, data):
        nonlocal renderer
        if k % 20 != 0:
            return
        if renderer is None:
            renderer = mujoco.Renderer(model, height=480, width=640)
        camera = mujoco.MjvCamera()
        camera.lookat[:] = (0, 0, 0)
        camera.distance = .065
        camera.azimuth = 90
        camera.elevation = -65
        renderer.update_scene(data, camera=camera)
        frames[name].append(renderer.render().copy())
    try:
        traces, _ = matched_actuated_unloading(
            mujoco, **protocol, frame_callback=capture if args.video else None)
    finally:
        if renderer is not None:
            renderer.close()
    csv_text, json_text = export_actuated_unloading(
        traces, source_sha=args.source_sha, **protocol)
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "telemetry.csv").write_text(csv_text, encoding="utf-8")
    (args.output / "summary.json").write_text(json_text, encoding="utf-8")
    if args.video:
        import imageio.v2 as imageio
        import numpy as np
        with imageio.get_writer(str(args.output / "matched.mp4"), fps=25) as writer:
            for opened, closed in zip(frames["open"], frames["closed"], strict=True):
                writer.append_data(np.concatenate((opened, closed), axis=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
