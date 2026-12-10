import pytest

from surgiguard.protocol_gate import assess_completion


def evidence():
    return dict(regression={"status": "passed"}, junit={"status": "passed"},
                native={"status": "passed"}, evidence={"status": "matched_current_revision"},
                experimental={"execution": {"grasp": {"status": "passed"}},
                              "inventory": {"counts": {"current_revision": 1}},
                              "benchmark_assessment": {"metrics_complete": True}},
                experiments=("grasp",))


def test_complete():
    result = assess_completion(**evidence())
    assert result["complete"] is True
    assert result["blockers"] == []


@pytest.mark.parametrize("field,blocker", [
    ("regression", "regression_execution"), ("junit", "regression_evidence"),
    ("native", "native_execution"), ("evidence", "native_integrity"),
])
def test_failed_stage(field, blocker):
    args = evidence()
    args[field] = {"status": "failed"}
    result = assess_completion(**args)
    assert not result["complete"]
    assert result["blockers"] == [blocker]


@pytest.mark.parametrize("field,blocker", [
    ("execution", "experiment_execution"), ("inventory", "experiment_provenance"),
    ("benchmark_assessment", "benchmark_metrics"),
])
def test_missing_experimental_evidence(field, blocker):
    args = evidence()
    del args["experimental"][field]
    result = assess_completion(**args)
    assert not result["complete"]
    assert result["blockers"] == [blocker]


@pytest.mark.parametrize("value", [False, 1, "true", None])
def test_metrics_must_be_boolean_true(value):
    args = evidence()
    args["experimental"]["benchmark_assessment"]["metrics_complete"] = value
    assert assess_completion(**args)["blockers"] == ["benchmark_metrics"]
