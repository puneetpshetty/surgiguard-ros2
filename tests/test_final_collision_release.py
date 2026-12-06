import json
from pathlib import Path
import pytest
from surgiguard.final_collision_release import audit

def inputs():
    root=Path("results/collision_release")
    return json.loads((root/"evidence.json").read_text()),json.loads((root/"goal_studies.json").read_text())

def test_scoped_release_preserves_failures():
    r=audit(*inputs())
    assert r["registered_pairs"]==780 and r["controller_episodes"]==1560
    assert r["physics_samples"]==4080000
    assert r["reference_nominal_pass"] and r["prospective_goal_pass"]
    assert r["retrospective_witness_pass"] and r["scoped_research_release_accepted"]
    assert not r["reference_adverse_pass"] and not r["unrestricted_release_approved"]
    assert not r["goal_studies"]["rc6"]["moving"]["checks"]["all_witnesses_audited"]

def test_incomplete_new_population_rejected():
    a,b=inputs();b["studies"][-1]["summary"]["completed_pairs"]=23
    with pytest.raises(ValueError,match="incomplete"):audit(a,b)

def test_failed_new_witness_blocks_acceptance():
    a,b=inputs();block=b["studies"][-1]["summary"]["cohorts"]["moving"]
    for row in block.values():row["witness_passes"]=11
    block["window_governed_detour"]["checks"]["all_witnesses_audited"]=False
    assert not audit(a,b)["scoped_research_release_accepted"]

def test_false_positive_check_rejected():
    a,b=inputs();block=b["studies"][-1]["summary"]["cohorts"]["moving"]["window_governed_detour"]
    block["p99_ms"]=21.
    with pytest.raises(ValueError,match="inconsistent recorded checks"):audit(a,b)

def test_failed_retrospective_audit_blocks_release():
    a,b=inputs();b["retrospective_witness"]["summary"]["passed"]=55
    assert not audit(a,b)["scoped_research_release_accepted"]
