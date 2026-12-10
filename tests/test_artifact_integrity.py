import hashlib
import json

import pytest

from surgiguard.artifact_integrity import check_summary_manifest


@pytest.mark.parametrize("revision,expected", [("a"*40, "matched_current_revision"),
                                                ("b"*40, "matched_other_revision")])
def test_exact_match(revision, expected):
    summary = {"source_sha": revision}
    raw = json.dumps(summary).encode()
    entry = {"source_sha": revision, "summary_sha256": hashlib.sha256(raw).hexdigest()}
    rows = check_summary_manifest({"grasp": entry}, {"grasp": (summary, raw)}, source_sha="a"*40)
    assert rows[0]["status"] == expected
    assert rows[1]["status"] == "missing_manifest_entry"
    assert rows[0]["observed_sha256"] == entry["summary_sha256"]


@pytest.mark.parametrize("case,expected", [("missing", "missing_summary"),
    ("revision", "revision_mismatch"), ("digest", "digest_mismatch"),
    ("invalid", "invalid_manifest_entry")])
def test_manifest_mismatch(case, expected):
    summary = {"source_sha": "a"*40}
    raw = json.dumps(summary).encode()
    entry = {"source_sha": "a"*40, "summary_sha256": hashlib.sha256(raw).hexdigest()}
    summaries = {"grasp": (summary, raw)}
    if case == "missing":
        summaries = {}
    elif case == "revision":
        entry["source_sha"] = "b"*40
    elif case == "digest":
        summaries["grasp"] = (summary, raw + b"\n")
    else:
        entry["summary_sha256"] = "bad"
    assert check_summary_manifest({"grasp": entry}, summaries, source_sha="a"*40)[0]["status"] == expected


def test_unknown_entry_rejected():
    with pytest.raises(ValueError):
        check_summary_manifest({"unknown": {}}, {}, source_sha="a"*40)


def test_manifest_cli(tmp_path, capsys):
    from surgiguard.evidence_inventory import main
    raw = json.dumps({"source_sha": "a"*40}).encode()
    summary = tmp_path / "summary.json"
    summary.write_bytes(raw)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"grasp": {"source_sha": "a"*40,
        "summary_sha256": hashlib.sha256(raw).hexdigest()}}), encoding="utf-8")
    assert main(["--source-sha", "a"*40, "--grasp", str(summary),
                 "--artifact-manifest", str(manifest)]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["artifact_integrity"][0]["status"] == "matched_current_revision"
    assert output["validation"] == "not_assessed"
    assert "artifact_review" in output["validation_backlog"][0]["pending_checks"]
