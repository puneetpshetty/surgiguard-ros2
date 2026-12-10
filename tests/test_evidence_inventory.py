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
