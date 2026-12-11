import json
import pytest

from surgiguard.benchmark_assessment import benchmark_assessment
from surgiguard.experiment_evidence import main, collect_experiments


def test_empty_assessment():
    report = benchmark_assessment({}, source_sha="a"*40)
    assert not report["metrics_complete"]
    assert report["validation"] == "not_assessed"
    assert all(m["value"] is None for row in report["rows"] for m in row["metrics"])


@pytest.mark.parametrize("value", [True, float("nan"), float("inf"), -1, "0"])
def test_invalid_tension(value):
    result = benchmark_assessment({"suture": {"source_sha": "a"*40,
        "peak_tension_N": value, "net_work_J": -.1}}, source_sha="a"*40)
    row = result["rows"][1]
    assert row["metrics"][0]["status"] == "invalid"
    assert row["metrics"][0]["value"] is None
    assert row["metrics"][1]["value"] == -.1


def test_zero_and_stale():
    result = benchmark_assessment({"suture": {"source_sha": "a"*40,
        "peak_tension_N": 0, "net_work_J": 0},
        "boundary": {"source_sha": "b"*40}}, source_sha="a"*40)
    assert result["rows"][1]["metrics_complete"]
    assert result["rows"][1]["metrics"][0]["value"] == 0
    assert result["rows"][3]["provenance"] == "other_revision"
    assert not result["rows"][3]["metrics_complete"]


def test_analytical_assessment_in_collection(tmp_path):
    for name in ("suture", "motion_conditioning", "boundary", "stereo_servo"):
        assert main([name, str(tmp_path / name), "--source-sha", "a"*40]) == 0
    result = collect_experiments(tmp_path, source_sha="a"*40)
    report = result["benchmark_assessment"]
    assert all(row["metrics_complete"] for row in report["rows"][1:])
    assert not report["metrics_complete"]
    json.dumps(report, allow_nan=False)


def test_grasp_schema():
    result = benchmark_assessment({"grasp": {"source_sha": "a"*40,
        "metrics": {"open": {"peak_abs_slip_m": .01},
                    "closed": {"peak_abs_slip_m": .001,
                               "residual_signed_slip_m": -.001,
                               "bilateral_contact_fraction": 1.1}}}},
        source_sha="a"*40)
    row = result["rows"][0]
    assert row["metrics"][2]["value"] == -.001
    assert row["metrics"][3]["status"] == "invalid"


@pytest.mark.parametrize("closed, expected", [(None, "invalid"), ([], "invalid"), ({}, "missing")])
def test_nested_metric_container(closed, expected):
    result = benchmark_assessment({"grasp": {"source_sha": "a"*40,
        "metrics": {"open": {"peak_abs_slip_m": 0}, "closed": closed}}},
        source_sha="a"*40)
    row = result["rows"][0]
    assert row["metrics"][0]["status"] == "available"
    assert all(m["status"] == expected for m in row["metrics"][1:])
    assert not row["metrics_complete"]


@pytest.mark.parametrize("summary, status, declared", [
    ({"source_sha": "a"*40}, "current_revision", "a"*40),
    ({"source_sha": "b"*40}, "other_revision", "b"*40),
    ({"source_sha": "bad"}, "invalid", None),
    (None, "missing", None),
])
def test_declared_benchmark_revision(summary, status, declared):
    summaries = {} if summary is None else {"suture": summary}
    row = benchmark_assessment(summaries, source_sha="a"*40)["rows"][1]
    assert row["provenance"] == status
    assert row["declared_source_sha"] == declared
    assert not row["metrics_complete"]


def test_metric_status_counts():
    report = benchmark_assessment({"suture": {"source_sha": "a"*40,
        "peak_tension_N": -1}}, source_sha="a"*40)
    rows = {row["experiment"]: row for row in report["rows"]}
    assert rows["suture"]["metric_status_counts"] == dict(available=0, missing=1, invalid=1, unavailable=0)
    assert rows["grasp"]["metric_status_counts"] == dict(available=0, missing=0, invalid=0, unavailable=4)
    for row in rows.values():
        assert sum(row["metric_status_counts"].values()) == len(row["metrics"])
