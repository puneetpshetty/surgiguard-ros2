"""Staged synthetic controller ablation; ideal kinematics, no native dynamics."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re

from .coupled_benchmark import PLANES, ZERO, _cap
from .coupled_contact import limit_advance
from .motion_conditioning import condition_velocity
from .orthopedic_boundary import plane_clearance, project_plane_velocities
from .stereo_geometry import servo_velocity, tracking_benchmark
from .tissue_surrogate import indentation_force, suture_tension

DT, SPEED, RADIUS = .01, .04, .005
FORCE_LIMIT, TENSION_LIMIT = .10, .12
MODES = ("raw", "conditioned", "geometric", "combined")
SCENARIOS = {
    "nominal": (.5, .003, (60, 61, 300)),
    "noisy": (2., .009, (60, 61, 300)),
    "outage": (.5, .003, tuple(range(130, 170)) + tuple(range(430, 470))),
}
# Fixed camera frame also serves as the ideal Cartesian execution frame.
PHASES = (("approach", 100, (.02, -.01, .198)),
          ("contact", 200, (.02, .02, .204)),
          ("retract", 100, (.02, .02, .198)),
          ("pull", 200, (.04, .02, .198)),
          ("release", 100, (.02, .02, .198)))


def clearance(p):
    return min(plane_clearance(p, q, n, tool_radius_m=RADIUS) for q, n in PLANES)


def command_step(p, state, estimate, *, mode, tremor, phase):
    """Return (filter state, executed ideal velocity); dropout resets memory.

    The component limits cannot worsen the fixed +X/+Y plane constraints:
    only positive X/Z velocities are reduced, never made negative. This
    ordering is not valid for arbitrary plane normals without rechecking.
    """
    if mode not in MODES or phase not in {x[0] for x in PHASES}:
        raise ValueError("unknown mode or phase")
    if estimate is None:
        return ZERO, ZERO
    v = servo_velocity(p, estimate, gain_per_s=8., max_speed_m_s=SPEED, dt_s=DT)
    v = _cap((v[0]+tremor, v[1], v[2]+tremor), SPEED)
    if mode != "raw":
        state, v = condition_velocity(v, state, dt_s=DT, cutoff_hz=2., scale=.7)
    if mode in ("geometric", "combined"):
        v = project_plane_velocities(p, v, PLANES, dt_s=DT, tool_radius_m=RADIUS)
    if mode == "combined":
        vx, vy, vz = v
        vz = limit_advance(p[2]-.20, vz, DT, stiffness=80., damping=.4, limit=FORCE_LIMIT)
        if phase in ("pull", "release"):
            vx = limit_advance(p[0]-.022, vx, DT, stiffness=50., damping=.1, limit=TENSION_LIMIT)
        v = (vx, vy, vz)
    return state, _cap(v, SPEED)


def run_scenario(name, *, seed=3700):
    if name not in SCENARIOS or type(seed) is not int:
        raise ValueError("unknown scenario or invalid seed")
    sigma, disturbance, drops = SCENARIOS[name]
    phases = [phase for phase, count, _ in PHASES for _ in range(count)]
    points = [target for _, count, target in PHASES for _ in range(count)]
    observations = tracking_benchmark(points, fx=400., fy=400., cx=320., cy=240.,
                                     baseline_m=.05, disparity_sigma_px=sigma, seed=seed)["rows"]
    rows = []
    for mode in MODES:
        p, state = (.02, .025, .198), ZERO
        previous_phase = None
        for i, (phase, sample) in enumerate(zip(phases, observations)):
            if phase != previous_phase:
                state = ZERO
                previous_phase = phase
            estimate = None if i in drops else sample["estimate_m"]
            tremor = disturbance * math.sin(2 * math.pi * 10 * i * DT)
            state, v = command_step(p, state, estimate, mode=mode, tremor=tremor, phase=phase)
            p = tuple(x + DT*y for x, y in zip(p, v))
            force = indentation_force(p[2]-.20, v[2])
            tension = (suture_tension(max(0., p[0]-.002), v[0])
                       if phase in ("pull", "release") else 0.)
            rows.append(dict(scenario=name, mode=mode, index=i, phase=phase,
                             time_s=(i+1)*DT, missing=estimate is None,
                             x_m=p[0], y_m=p[1], z_m=p[2], vx_m_s=v[0],
                             vy_m_s=v[1], vz_m_s=v[2], clearance_m=clearance(p),
                             force_N=force, tension_N=tension,
                             tracking_error_m=math.dist(p, sample["truth_m"])))
    return rows


def summarize(rows):
    result = {}
    for name in SCENARIOS:
        result[name] = {}
        for mode in MODES:
            path = [r for r in rows if r["scenario"] == name and r["mode"] == mode]
            if not path:
                raise ValueError("missing scenario/mode evidence")
            result[name][mode] = dict(samples=len(path), missing_samples=sum(r["missing"] for r in path),
                min_clearance_m=min(r["clearance_m"] for r in path),
                peak_force_N=max(r["force_N"] for r in path), peak_tension_N=max(r["tension_N"] for r in path),
                clearance_violations=sum(r["clearance_m"] < -1e-9 for r in path),
                force_exceedances=sum(r["force_N"] > FORCE_LIMIT+1e-9 for r in path),
                tension_exceedances=sum(r["tension_N"] > TENSION_LIMIT+1e-9 for r in path),
                max_speed_m_s=max(math.hypot(r["vx_m_s"], r["vy_m_s"], r["vz_m_s"]) for r in path),
                tracking_rmse_m=math.sqrt(math.fsum(r["tracking_error_m"]**2 for r in path)/len(path)),
                final_force_N=path[-1]["force_N"], final_tension_N=path[-1]["tension_N"])
    return result


def run_suite(*, seed=3700):
    rows = [row for name in SCENARIOS for row in run_scenario(name, seed=seed)]
    return rows, dict(model="staged_ideal_kinematics", seed=seed, dt_s=DT,
                      speed_m_s=SPEED, tool_radius_m=RADIUS, planes=PLANES, phases=PHASES,
                      scenarios=SCENARIOS, force_limit_N=FORCE_LIMIT, tension_limit_N=TENSION_LIMIT,
                      metrics=summarize(rows), clinical_validation="not_assessed")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--seed", type=int, default=3700)
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[0-9a-f]{40}", args.source_sha):
        parser.error("full lowercase source SHA required")
    rows, summary = run_suite(seed=args.seed)
    args.output.mkdir(parents=True, exist_ok=False)
    telemetry = args.output / "telemetry.csv"
    with telemetry.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    summary.update(source_sha=args.source_sha, provenance="caller_asserted",
                   telemetry_sha256=hashlib.sha256(telemetry.read_bytes()).hexdigest())
    (args.output / "summary.json").write_text(json.dumps(summary, sort_keys=True,
        indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
