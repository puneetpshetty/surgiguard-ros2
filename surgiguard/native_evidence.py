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


def inspect_native_evidence(directory, *, source_sha):
    """Check a fixed native manifest against actual files without trusting its paths."""
    if not _valid_sha(source_sha):
        raise ValueError("full lowercase source SHA required")
    root = Path(directory)
    result = dict(experiment="modular_twin", source_sha=None,
                  validation="not_assessed")
    try:
        manifest = json.loads((root / "native_manifest.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return dict(result, status="missing_manifest")
    except (OSError, ValueError):
        return dict(result, status="invalid_manifest")
    revision = manifest.get("source_sha") if isinstance(manifest, dict) else None
    if not _valid_sha(revision):
        return dict(result, status="invalid_manifest")
    result["source_sha"] = revision
    files = manifest.get("files")
    expected = {"summary.json", "motion.csv", "surgiguard_modular.urdf"}
    if (manifest.get("experiment") != "modular_twin"
            or manifest.get("scope") != "synthetic_native_evidence"
            or not isinstance(files, dict) or set(files) != expected):
        return dict(result, status="invalid_manifest")
    import re
    for entry in files.values():
        if (not isinstance(entry, dict) or set(entry) != {"bytes", "sha256"}
                or type(entry["bytes"]) is not int or entry["bytes"] <= 0
                or not isinstance(entry["sha256"], str)
                or re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]) is None):
            return dict(result, status="invalid_manifest")
    try:
        actual = native_manifest(root, source_sha=revision)
    except FileNotFoundError:
        return dict(result, status="missing_artifact")
    except (OSError, ValueError):
        return dict(result, status="invalid_artifact")
    mismatches = sorted(name for name in expected if files[name] != actual["files"][name])
    if mismatches:
        return dict(result, status="integrity_mismatch", mismatched_files=mismatches)
    return dict(result, status=("matched_current_revision" if revision == source_sha
                                else "matched_other_revision"))
