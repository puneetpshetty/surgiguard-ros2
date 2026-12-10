"""Revision-linked manifests for native synthetic twin outputs."""
import hashlib
import json
from pathlib import Path

from .evidence_inventory import _valid_sha


def native_manifest(directory, *, source_sha):
    """Hash the actual summary and telemetry bytes; do not infer a test pass."""
    if not _valid_sha(source_sha):
        raise ValueError("full lowercase source SHA required")
    root = Path(directory)
    raw = (root / "summary.json").read_bytes()
    summary = json.loads(raw.decode("utf-8"))
    if not isinstance(summary, dict) or summary.get("source_sha") != source_sha:
        raise ValueError("native summary revision mismatch")
    files = {}
    for name in ("summary.json", "motion.csv", "surgiguard_modular.urdf"):
        data = raw if name == "summary.json" else (root / name).read_bytes()
        if not data:
            raise ValueError(f"empty native artifact: {name}")
        files[name] = dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    return dict(source_sha=source_sha, experiment="modular_twin",
                scope="synthetic_native_evidence", validation="not_assessed",
                files=files)
