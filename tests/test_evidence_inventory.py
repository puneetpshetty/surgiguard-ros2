import pytest
from surgiguard.evidence_inventory import evidence_inventory, EXPERIMENTS


def test_empty_inventory():
    result = evidence_inventory({}, source_sha="a"*40)
    assert result["counts"]["missing"] == len(EXPERIMENTS)
    assert all(row["source_sha"] is None for row in result["rows"])


def test_mixed_inventory():
    result = evidence_inventory({"grasp": {"source_sha": "a"*40},
                                 "suture": {"source_sha": "b"*40},
                                 "boundary": None}, source_sha="a"*40)
    assert result["counts"] == dict(missing=2, invalid=1, other_revision=1, current_revision=1)
    assert result["rows"][1]["source_sha"] == "b"*40
    assert "passed" not in result["rows"][0]


@pytest.mark.parametrize("sha", ["", "g"*40, None])
def test_invalid_revision(sha):
    with pytest.raises(ValueError):
        evidence_inventory({}, source_sha=sha)


def test_unknown_experiment():
    with pytest.raises(ValueError):
        evidence_inventory({"unknown": {}}, source_sha="a"*40)


def test_report_cli(tmp_path, capsys):
    import json
    from surgiguard.evidence_inventory import main
    summary = tmp_path / "summary.json"
    summary.write_text(json.dumps({"source_sha": "a"*40}), encoding="utf-8")
    args = ["--source-sha", "a"*40, "--stereo-servo", str(summary)]
    assert main(args) == 0
    first = capsys.readouterr().out
    assert main(args) == 0
    assert capsys.readouterr().out == first
    report = json.loads(first)
    assert report["counts"]["current_revision"] == 1
    assert report["counts"]["missing"] == 4
    assert report["validation"] == "not_assessed"


@pytest.mark.parametrize("contents", [None, "{broken"])
def test_report_cli_bad_file(tmp_path, capsys, contents):
    from surgiguard.evidence_inventory import main
    path = tmp_path / "summary.json"
    if contents is not None:
        path.write_text(contents, encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        main(["--source-sha", "a"*40, "--grasp", str(path)])
    assert exc.value.code == 2
    assert capsys.readouterr().out == ""


def test_report_cli_invalid_summary(tmp_path, capsys):
    import json
    from surgiguard.evidence_inventory import main
    path = tmp_path / "summary.json"
    path.write_text("null", encoding="utf-8")
    assert main(["--source-sha", "a"*40, "--boundary", str(path)]) == 0
    assert json.loads(capsys.readouterr().out)["counts"]["invalid"] == 1


def test_backlog_preserves_revision_without_claiming_pass():
    from surgiguard.evidence_inventory import validation_backlog
    inventory = evidence_inventory({"grasp": {"source_sha": "a"*40},
                                    "suture": {"source_sha": "b"*40}},
                                   source_sha="a"*40)
    rows = validation_backlog(inventory)
    assert len(rows) == len(EXPERIMENTS)
    assert rows[0]["evidence_status"] == "current_revision"
    assert rows[1]["evidence_source_sha"] == "b"*40
    assert rows[2]["evidence_source_sha"] is None
    assert all(row["pending_checks"] == [
        "regression", "native_integration", "artifact_review"] for row in rows)
    assert "pending_checks" not in inventory["rows"][0]


def test_cli_backlog(tmp_path, capsys):
    import json
    from surgiguard.evidence_inventory import main
    assert main(["--source-sha", "a"*40]) == 0
    report = json.loads(capsys.readouterr().out)
    assert len(report["validation_backlog"]) == len(EXPERIMENTS)
    assert all(row["evidence_status"] == "missing"
               for row in report["validation_backlog"])
