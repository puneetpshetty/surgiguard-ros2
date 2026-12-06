import json
import csv
from pathlib import Path
import pytest
from surgiguard.risk_revalidation import scenario, N_PAIRS, MODES, POLICIES, SEED_BASE
from surgiguard.heldout_validation import scenario as original, aggregate
from surgiguard.dropout_revalidation import scenario as independent

def test_new_population_and_policy_frozen():
    assert POLICIES==("retreat","risk")
    xs=[scenario(i) for i in range(N_PAIRS)]
    assert len({s.seed for s in xs})==100
    assert sum(s.cohort=="nominal" for s in xs)==50
    assert not ({s.seed for s in xs}&{original(i).seed for i in range(500)})
    assert not ({s.seed for s in xs}&{independent(i).seed for i in range(100)})

def test_risk_fallback_counts_are_not_hidden(tmp_path):
    root=tmp_path/"data";root.mkdir()
    rows=[dict(index=0,seed=SEED_BASE,cohort="nominal",mode=m,decisions=2,
        contact_samples=0,trial_task_proxy_pass=True,retreats=0,hold_decisions=0,
        risk_decisions=int(m==MODES[1]),fallback_decisions=int(m==MODES[1]),
        min_gap_mm=12.,reference_audit_pass=True,deadline_misses=0) for m in MODES]
    (root/"trials.json").write_text(json.dumps(rows))
    with (root/"timing.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["index","cohort","mode","decision","ms"])
        for m in MODES:
            for k in range(2):w.writerow([0,"nominal",m,k,1.])
    out=tmp_path/"out"
    aggregate(root,out,expected=1,modes=MODES,seed_base=SEED_BASE)
    s=json.loads((out/"summary.json").read_text())["cohorts"]["nominal"][MODES[1]]
    assert s["risk_fraction"]==.5 and s["fallback_fraction"]==.5
    assert not s["acceptance_checks"]["fallback"]
