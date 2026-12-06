import copy
import json
from pathlib import Path

import pytest
from surgiguard.collision_release import audit

def evidence():
    return json.loads(Path("results/collision_release/evidence.json").read_text())

def test_registered_release_gate():
    g=audit(evidence())
    assert g["pairs"]==600 and g["episodes"]==1200 and g["nominal_episodes"]==600
    assert g["nominal_pass"]
    assert not g["adverse_all_pass"] and not g["unrestricted_release_approved"]
    assert g["adverse_contact_episodes"]==205

def test_incomplete_data_rejected():
    e=evidence();e["studies"][0]["summary"]["completed_pairs"]-=1
    with pytest.raises(ValueError,match="incomplete"):audit(e)

def test_false_acceptance_rejected():
    e=evidence();e["studies"][0]["summary"]["cohorts"]["nominal"]["fixed_age_reserve"]["min_clearance_mm"]=1.
    with pytest.raises(ValueError,match="inconsistent"):audit(e)

def test_cohort_and_numeric_checks():
    e=evidence();e["studies"][0]["summary"]["cohorts"]["nominal"]["fixed_age_reserve"]["p99_decision_ms"]=float("nan")
    with pytest.raises(ValueError,match="invalid metrics"):audit(e)
