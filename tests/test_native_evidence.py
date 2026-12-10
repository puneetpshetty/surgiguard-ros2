import hashlib
import json

import pytest

from surgiguard.native_evidence import native_manifest


def fixture(root, sha="a"*40):
    (root / "summary.json").write_text(json.dumps({"source_sha": sha}), encoding="utf-8")
    (root / "motion.csv").write_bytes(b"time_s,contact_count\n0.002,0\n")
    (root / "surgiguard_modular.urdf").write_bytes(b"<robot/>")


def test_manifest_exact_bytes(tmp_path):
    fixture(tmp_path)
    result = native_manifest(tmp_path, source_sha="a"*40)
    assert result == native_manifest(tmp_path, source_sha="a"*40)
    assert result["validation"] == "not_assessed"
    assert len(result["files"]) == 3
    for name, entry in result["files"].items():
        raw = (tmp_path / name).read_bytes()
        assert entry == {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def test_revision_mismatch(tmp_path):
    fixture(tmp_path, "b"*40)
    with pytest.raises(ValueError, match="revision mismatch"):
        native_manifest(tmp_path, source_sha="a"*40)


def test_invalid_revision(tmp_path):
    with pytest.raises(ValueError, match="full lowercase"):
        native_manifest(tmp_path, source_sha="bad")


def test_missing_artifact(tmp_path):
    fixture(tmp_path)
    (tmp_path / "motion.csv").unlink()
    with pytest.raises(FileNotFoundError):
        native_manifest(tmp_path, source_sha="a"*40)


def test_empty_artifact(tmp_path):
    fixture(tmp_path)
    (tmp_path / "motion.csv").write_bytes(b"")
    with pytest.raises(ValueError, match="empty native artifact"):
        native_manifest(tmp_path, source_sha="a"*40)
