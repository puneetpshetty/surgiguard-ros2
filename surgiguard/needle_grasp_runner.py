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
    traces, _ = matched_actuated_unloading(mujoco, **protocol)
    csv_text, json_text = export_actuated_unloading(
        traces, source_sha=args.source_sha, **protocol)
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "telemetry.csv").write_text(csv_text, encoding="utf-8")
    (args.output / "summary.json").write_text(json_text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
