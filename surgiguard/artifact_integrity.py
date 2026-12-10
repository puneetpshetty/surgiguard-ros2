"""Check caller-supplied summary manifests without inferring validation."""
import hashlib
import re
from collections.abc import Mapping

from .evidence_inventory import EXPERIMENTS, _valid_sha


def check_summary_manifest(manifest, summaries, *, source_sha):
    """Compare exact summary bytes and revision against manifest assertions.

    summaries maps experiment names to (parsed JSON, original bytes). No file
    paths are taken from the manifest. Matching bytes do not authenticate it.
    """
    if not _valid_sha(source_sha):
        raise ValueError("full lowercase source SHA required")
    if not isinstance(manifest, Mapping) or set(manifest) - set(EXPERIMENTS):
        raise ValueError("invalid manifest or unknown experiment")
    rows = []
    for name in EXPERIMENTS:
        entry = manifest.get(name)
        summary, raw = summaries.get(name, (None, None))
        revision = entry.get("source_sha") if isinstance(entry, Mapping) else None
        digest = entry.get("summary_sha256") if isinstance(entry, Mapping) else None
        observed = hashlib.sha256(raw).hexdigest() if isinstance(raw, bytes) else None
        if name not in manifest:
            status = "missing_manifest_entry"
        elif not _valid_sha(revision) or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            status = "invalid_manifest_entry"
        elif observed is None:
            status = "missing_summary"
        elif not isinstance(summary, Mapping) or summary.get("source_sha") != revision:
            status = "revision_mismatch"
        elif observed != digest:
            status = "digest_mismatch"
        else:
            status = "matched_current_revision" if revision == source_sha else "matched_other_revision"
        rows.append(dict(experiment=name, status=status, observed_sha256=observed))
    return rows
