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


def write_manifest(root, sha="a"*40):
    fixture(root, sha)
    manifest = native_manifest(root, source_sha=sha)
    path = root / "native_manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return path


@pytest.mark.parametrize("revision,status", [
    ("a"*40, "matched_current_revision"), ("b"*40, "matched_other_revision")])
def test_inspect_native_revision(tmp_path, revision, status):
    from surgiguard.native_evidence import inspect_native_evidence
    write_manifest(tmp_path, revision)
    row = inspect_native_evidence(tmp_path, source_sha="a"*40)
    assert row["status"] == status
    assert row["source_sha"] == revision
    assert row["validation"] == "not_assessed"


@pytest.mark.parametrize("case,status", [
    ("absent", "missing_manifest"), ("missing", "missing_artifact"),
    ("tampered", "integrity_mismatch"), ("unexpected", "invalid_manifest"),
    ("invalid_summary", "invalid_artifact")])
def test_inspect_native_failures(tmp_path, case, status):
    from surgiguard.native_evidence import inspect_native_evidence
    manifest = write_manifest(tmp_path)
    if case == "absent":
        manifest.unlink()
    elif case == "missing":
        (tmp_path / "motion.csv").unlink()
    elif case == "tampered":
        (tmp_path / "motion.csv").write_bytes(b"tampered")
    elif case == "unexpected":
        data = json.loads(manifest.read_text(encoding="utf-8"))
        data["files"]["../outside"] = data["files"]["motion.csv"]
        manifest.write_text(json.dumps(data), encoding="utf-8")
    else:
        (tmp_path / "summary.json").write_text("null", encoding="utf-8")
    row = inspect_native_evidence(tmp_path, source_sha="a"*40)
    assert row["status"] == status
    if case == "tampered":
        assert row["mismatched_files"] == ["motion.csv"]


def test_native_report_cli(tmp_path, capsys):
    from surgiguard.evidence_inventory import main
    write_manifest(tmp_path)
    assert main(["--source-sha", "a"*40, "--native-directory", str(tmp_path)]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["native_evidence"]["status"] == "matched_current_revision"
    assert output["validation"] == "not_assessed"
    assert all(row["pending_checks"] for row in output["validation_backlog"])
