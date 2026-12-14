"""Coupled stereo, motion conditioning and boundary benchmark; ideal kinematics only."""
import argparse
import csv
import json
import math
from pathlib import Path
import re

from .motion_conditioning import condition_velocity
from .orthopedic_boundary import plane_clearance, project_plane_velocities
from .stereo_geometry import servo_velocity, tracking_benchmark

MODES = ("raw", "conditioned", "projected")
PLANES = (((0., 0., 0.), (1., 0., 0.)), ((0., 0., 0.), (0., 1., 0.)))
ZERO = (0., 0., 0.)


def _cap(v, speed):
    norm = math.hypot(*v)
    return tuple(x * min(1., speed / norm) for x in v) if norm else ZERO


def run_benchmark(*, seed=3500, disparity_sigma_px=.5, tremor_m_s=.006):
    """Three matched paths using the same noisy observations and dropouts.

    The projected path applies the geometric constraint last. A missing
    observation holds every path and clears filter memory before reacquisition.
    The static spherical proxy is not a native robot or a safety guarantee.
    """
    if not math.isfinite(tremor_m_s) or tremor_m_s < 0:
        raise ValueError("invalid tremor amplitude")
    if type(seed) is not int:
        raise ValueError("integer seed required")
    dt, speed, radius = .01, .04, .005
    initial = (.025, .025, .20)
    points = [(-.015, -.01, .20 + .002 * math.sin(2 * math.pi * i * dt))
              for i in range(200)]
    drops = (40, 41, 100)
    stereo = tracking_benchmark(points, fx=400., fy=400., cx=320., cy=240.,
                                baseline_m=.05, disparity_sigma_px=disparity_sigma_px,
                                seed=seed)
    def clearance(p):
        return min(plane_clearance(p, q, n, tool_radius_m=radius) for q, n in PLANES)
    positions = dict.fromkeys(MODES, initial)
    states = dict.fromkeys(MODES, ZERO)
    metrics = {mode: dict(min_clearance_m=clearance(initial), squared_error=0.,
                          max_speed_m_s=0., negative_clearance_samples=0) for mode in MODES}
    rows = []
    for i, sample in enumerate(stereo["rows"]):
        estimate = None if i in drops else sample["estimate_m"]
        tremor = tremor_m_s * math.sin(2 * math.pi * 10 * i * dt)
        for mode in MODES:
            p = positions[mode]
            if estimate is None:
                states[mode] = v = ZERO
            else:
                command = servo_velocity(p, estimate, gain_per_s=4., max_speed_m_s=speed, dt_s=dt)
                v = _cap((command[0] + tremor, command[1], command[2]), speed)
                if mode != "raw":
                    states[mode], v = condition_velocity(v, states[mode], dt_s=dt,
                                                         cutoff_hz=2., scale=.7)
                if mode == "projected":
                    v = project_plane_velocities(p, v, PLANES, dt_s=dt, tool_radius_m=radius)
                v = _cap(v, speed)
            p = tuple(a + dt * b for a, b in zip(p, v))
            positions[mode] = p
            c = clearance(p)
            error = math.dist(p, sample["truth_m"])
            m = metrics[mode]
            m["min_clearance_m"] = min(m["min_clearance_m"], c)
            m["squared_error"] += error ** 2
            m["max_speed_m_s"] = max(m["max_speed_m_s"], math.hypot(*v))
            m["negative_clearance_samples"] += int(c < -1e-9)
            rows.append(dict(index=i, mode=mode, time_s=(i+1)*dt, missing=estimate is None,
                             x_m=p[0], y_m=p[1], z_m=p[2], vx_m_s=v[0], vy_m_s=v[1],
                             vz_m_s=v[2], clearance_m=c, tracking_error_m=error))
    for m in metrics.values():
        m["tracking_rmse_m"] = math.sqrt(m.pop("squared_error") / len(points))
    summary = dict(model="coupled_ideal_kinematics", samples_per_mode=len(points),
                   seed=seed, disparity_sigma_px=disparity_sigma_px, tremor_m_s=tremor_m_s,
                   dt_s=dt, max_command_speed_m_s=speed, tool_radius_m=radius,
                   cutoff_hz=2., scale=.7, gain_per_s=4., tremor_hz=10.,
                   initial_m=initial, planes=PLANES, forced_dropout_indices=drops,
                   missing_samples=sum(row["missing"] for row in rows if row["mode"] == "raw"),
                   metrics=metrics, clinical_validation="not_assessed")
    return rows, summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--seed", type=int, default=3500)
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[0-9a-f]{40}", args.source_sha):
        parser.error("full lowercase source SHA required")
    rows, summary = run_benchmark(seed=args.seed)
    summary.update(source_sha=args.source_sha, provenance="caller_asserted")
    args.output.mkdir(parents=True, exist_ok=False)
    with (args.output / "telemetry.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (args.output / "summary.json").write_text(json.dumps(summary, sort_keys=True,
        indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
