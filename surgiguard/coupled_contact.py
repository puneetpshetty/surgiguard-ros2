"""Coupled virtual tip, contact and filament benchmark; analytical only."""
import argparse
import csv
import json
import math
from pathlib import Path
import re

from .tissue_surrogate import indentation_force, suture_tension

DT = .01
MODES = ("unlimited", "limited")
SURFACE = .20
ANCHOR = .02
FORCE_LIMIT = .10
TENSION_LIMIT = .12


def limit_advance(depth, velocity, dt, *, stiffness, damping, limit):
    """Cap positive speed against a post-step unilateral Kelvin-Voigt law.

    Depth is signed extension in metres. Withdrawal is never inhibited.
    Existing overload is not erased; zero advance may still leave overload.
    """
    if not all(math.isfinite(v) for v in (depth, velocity, dt, stiffness, damping, limit)):
        raise ValueError("nonfinite input")
    if dt <= 0 or stiffness <= 0 or damping < 0 or limit < 0:
        raise ValueError("invalid limit protocol")
    if velocity <= 0:
        return velocity
    if depth + dt * velocity <= 0:
        return velocity
    bound = (limit - stiffness * depth) / (stiffness * dt + damping)
    # A step ending exactly at slack/contact onset carries no reaction.
    return min(velocity, max(0., -depth / dt, bound))


def run_benchmark(*, disturbance_m_s=.003):
    """Matched approach, retract and pull, with sampled observation dropouts.

    A virtual tip is rigidly attached to a commanded point; filament length
    is a prescribed function of X displacement, not a simulated suture mesh.
    Force and tension are independent analytic reactions, not native dynamics.
    """
    if not math.isfinite(disturbance_m_s) or disturbance_m_s < 0:
        raise ValueError("invalid disturbance")
    rows = []
    for mode in MODES:
        x, z = .02, .198
        for i in range(450):
            phase = "contact" if i < 150 else "retract" if i < 250 else "pull"
            target_x = .04 if phase == "pull" else .02
            target_z = .204 if phase == "contact" else .198
            missing = i in (60, 61, 300)
            vx = vz = 0.
            if not missing:
                vx = max(-.02, min(.02, 8 * (target_x - x)))
                vz = max(-.02, min(.02, 8 * (target_z - z)))
                if phase == "contact":
                    vz = max(-.02, min(.02, vz + disturbance_m_s * math.sin(2 * math.pi * 10 * i * DT)))
                if mode == "limited":
                    vz = limit_advance(z - SURFACE, vz, DT, stiffness=80., damping=.4, limit=FORCE_LIMIT)
                    if phase == "pull":
                        vx = limit_advance(x - ANCHOR - .002, vx, DT, stiffness=50., damping=.1, limit=TENSION_LIMIT)
            x += DT * vx
            z += DT * vz
            force = indentation_force(z - SURFACE, vz)
            tension = suture_tension(max(0., .018 + x - ANCHOR), vx) if phase == "pull" else 0.
            rows.append(dict(mode=mode, index=i, phase=phase, time_s=(i+1)*DT,
                             missing=missing, x_m=x, z_m=z, vx_m_s=vx, vz_m_s=vz,
                             indentation_m=max(0., z-SURFACE), force_N=force, tension_N=tension))
    metrics = {}
    for mode in MODES:
        path = [r for r in rows if r["mode"] == mode]
        metrics[mode] = dict(peak_force_N=max(r["force_N"] for r in path),
                             peak_tension_N=max(r["tension_N"] for r in path),
                             force_exceedance_samples=sum(r["force_N"] > FORCE_LIMIT+1e-9 for r in path),
                             tension_exceedance_samples=sum(r["tension_N"] > TENSION_LIMIT+1e-9 for r in path),
                             release_force_N=path[249]["force_N"], final_x_m=path[-1]["x_m"],
                             force_impulse_N_s=DT*math.fsum(r["force_N"] for r in path),
                             tension_impulse_N_s=DT*math.fsum(r["tension_N"] for r in path))
    return rows, dict(model="coupled_analytical_contact_filament", samples_per_mode=450,
                      dt_s=DT, force_limit_N=FORCE_LIMIT, tension_limit_N=TENSION_LIMIT,
                      disturbance_m_s=disturbance_m_s, dropout_indices=[60,61,300],
                      metrics=metrics, clinical_validation="not_assessed")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source-sha", required=True)
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[0-9a-f]{40}", args.source_sha):
        parser.error("full lowercase source SHA required")
    rows, summary = run_benchmark()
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
