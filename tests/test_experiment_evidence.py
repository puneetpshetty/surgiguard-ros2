import json
import pytest

from surgiguard.evidence_inventory import EXPERIMENTS
from surgiguard.experiment_evidence import main, collect_experiments


@pytest.mark.parametrize("name", EXPERIMENTS[1:])
def test_analytical_output(tmp_path, name):
    path = tmp_path / name
    assert main([name, str(path), "--source-sha", "a"*40]) == 0
    result = collect_experiments(tmp_path, source_sha="a"*40)
    assert result["inventory"]["counts"]["current_revision"] == 1
    assert name in result["manifest"]
    assert result["validation"] == "not_assessed"


def test_collect_rejects_incomplete_or_wrong_revision(tmp_path):
    for name, sha, csv in (("grasp", "b"*40, "header\n1\n"),
                           ("suture", "a"*40, "header\n")):
        path = tmp_path / name
        path.mkdir()
        (path / "summary.json").write_text(json.dumps({"source_sha": sha}))
        (path / "telemetry.csv").write_text(csv)
    result = collect_experiments(tmp_path, source_sha="a"*40)
    assert result["inventory"]["counts"]["missing"] == 5
    assert not result["manifest"]


def test_collect_empty(tmp_path):
    result = collect_experiments(tmp_path, source_sha="a"*40)
    assert len(result["summary_integrity"]) == 5
    assert all(row["status"] == "missing_manifest_entry"
               for row in result["summary_integrity"])
