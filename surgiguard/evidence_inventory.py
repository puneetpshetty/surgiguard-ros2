"""Read-only inventory of synthetic experiment summary provenance."""
import re
from collections.abc import Mapping

EXPERIMENTS = ("grasp", "suture", "motion_conditioning", "boundary", "stereo_servo")


def _valid_sha(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def evidence_inventory(summaries, *, source_sha):
    """Classify caller-provided summaries; never infer test or native success."""
    if not _valid_sha(source_sha):
        raise ValueError("full lowercase source SHA required")
    if not isinstance(summaries, Mapping) or set(summaries) - set(EXPERIMENTS):
        raise ValueError("unknown experiment or invalid inventory")
    rows = []
    for name in EXPERIMENTS:
        summary = summaries.get(name)
        revision = summary.get("source_sha") if isinstance(summary, Mapping) else None
        if name not in summaries:
            status = "missing"
        elif not _valid_sha(revision):
            status = "invalid"
        elif revision != source_sha:
            status = "other_revision"
        else:
            status = "current_revision"
        rows.append(dict(experiment=name, status=status,
                         source_sha=revision if _valid_sha(revision) else None))
    return dict(source_sha=source_sha, rows=rows,
                counts={status: sum(row["status"] == status for row in rows)
                        for status in ("missing", "invalid", "other_revision", "current_revision")})


def validation_backlog(inventory):
    """List required checks without treating provenance as validation."""
    return [
        dict(experiment=row["experiment"], evidence_status=row["status"],
             evidence_source_sha=row["source_sha"],
             pending_checks=["regression", "native_integration", "artifact_review"])
        for row in inventory["rows"]
    ]


def main(argv=None):
    """Read explicitly supplied JSON summaries and emit provenance-only JSON."""
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--artifact-manifest", type=Path)
    parser.add_argument("--native-directory", type=Path)
    for name in EXPERIMENTS:
        parser.add_argument("--" + name.replace("_", "-"), type=Path)
    args = parser.parse_args(argv)
    summaries = {}
    summary_bytes = {}
    for name in EXPERIMENTS:
        path = getattr(args, name)
        if path is not None:
            try:
                raw = path.read_bytes()
                summaries[name] = json.loads(raw.decode("utf-8"))
                summary_bytes[name] = (summaries[name], raw)
            except (OSError, ValueError) as exc:
                parser.error(f"{name}: {exc}")
    try:
        result = evidence_inventory(summaries, source_sha=args.source_sha)
    except ValueError as exc:
        parser.error(str(exc))
    result["scope"] = "synthetic_provenance_only"
    result["validation"] = "not_assessed"
    result["validation_backlog"] = validation_backlog(result)
    if args.artifact_manifest is not None:
        from .artifact_integrity import check_summary_manifest
        try:
            manifest = json.loads(args.artifact_manifest.read_text(encoding="utf-8"))
            result["artifact_integrity"] = check_summary_manifest(
                manifest, summary_bytes, source_sha=args.source_sha)
        except (OSError, ValueError) as exc:
            parser.error(f"artifact manifest: {exc}")
    if args.native_directory is not None:
        from .native_evidence import inspect_native_evidence
        result["native_evidence"] = inspect_native_evidence(
            args.native_directory, source_sha=args.source_sha)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
