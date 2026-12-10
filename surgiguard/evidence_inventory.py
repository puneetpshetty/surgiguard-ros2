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
