"""Generate independent synthetic evidence; no coupled robot dynamics."""
import argparse
import hashlib
import json
from pathlib import Path

from .evidence_inventory import _valid_sha, EXPERIMENTS, evidence_inventory
from .artifact_integrity import check_summary_manifest
from .benchmark_assessment import benchmark_assessment


def generate_analytical(name, *, source_sha):
    if name == "suture":
        from .tissue_surrogate import suture_evidence
        return suture_evidence(source_sha=source_sha)
    if name == "motion_conditioning":
        from .motion_conditioning import motion_evidence
        return motion_evidence(source_sha=source_sha)
    if name == "boundary":
        from .orthopedic_boundary import boundary_evidence
        return boundary_evidence(source_sha=source_sha)
    if name == "stereo_servo":
        from .stereo_geometry import servo_evidence
        points = [(0.02, 0.0, 0.20)] * 100
        return servo_evidence(points, (0., 0., .20), source_sha=source_sha,
                              fx=400., fy=400., cx=320., cy=240.,
                              baseline_m=.05, gain_per_s=4.,
                              max_speed_m_s=.03, dt_s=.01,
                              dropout_indices=(20, 21, 60))
    raise ValueError("unknown analytical experiment")


def collect_experiments(root, *, source_sha):
    """Read fixed experiment output locations; distinguish incomplete evidence."""
    if not _valid_sha(source_sha):
        raise ValueError("full lowercase source SHA required")
    root = Path(root)
    summaries, raw_summaries, manifest, files = {}, {}, {}, {}
    for name in EXPERIMENTS:
        folder = root / name
        try:
            raw = (folder / "summary.json").read_bytes()
            csv = (folder / "telemetry.csv").read_bytes()
            summary = json.loads(raw.decode("utf-8"))
            if (not isinstance(summary, dict) or summary.get("source_sha") != source_sha
                    or len(csv.splitlines()) < 2):
                raise ValueError("invalid experiment output")
        except (OSError, ValueError):
            continue
        summaries[name] = summary
        raw_summaries[name] = (summary, raw)
        manifest[name] = dict(source_sha=source_sha,
                              summary_sha256=hashlib.sha256(raw).hexdigest())
        files[name] = dict(telemetry_sha256=hashlib.sha256(csv).hexdigest(),
                           telemetry_bytes=len(csv))
    return dict(inventory=evidence_inventory(summaries, source_sha=source_sha),
                manifest=manifest,
                summary_integrity=check_summary_manifest(manifest, raw_summaries,
                                                         source_sha=source_sha),
                telemetry=files, validation="not_assessed",
                benchmark_assessment=benchmark_assessment(summaries, source_sha=source_sha))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=EXPERIMENTS[1:])
    parser.add_argument("output", type=Path)
    parser.add_argument("--source-sha", required=True)
    args = parser.parse_args(argv)
    if not _valid_sha(args.source_sha):
        parser.error("full lowercase source SHA required")
    csv, summary = generate_analytical(args.name, source_sha=args.source_sha)
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "telemetry.csv").write_bytes(csv.encode("utf-8"))
    (args.output / "summary.json").write_bytes(summary.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
