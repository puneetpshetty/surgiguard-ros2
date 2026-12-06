import json
import csv
import pytest
from surgiguard.dropout_revalidation import scenario, exact_discordance_p, N_PAIRS, MODES, SEED_BASE
from surgiguard.heldout_validation import scenario as original, aggregate, reference_audit

def test_disjoint_population():
    xs=[scenario(i) for i in range(N_PAIRS)]
    assert len({x.seed for x in xs})==100
    assert sum(x.cohort=="nominal" for x in xs)==50
    assert not ({x.seed for x in xs}&{original(i).seed for i in range(500)})
    assert scenario(1)==xs[1]
    assert original(1).seed==100001

def test_exact_paired_test():
    assert exact_discordance_p(0,0)==1.
    assert exact_discordance_p(5,0)==pytest.approx(.0625)
    assert exact_discordance_p(1,1)==1.
    with pytest.raises(ValueError): exact_discordance_p(-1,2)

def test_aggregate_tracks_hold_and_checks_timing(tmp_path):
    root=tmp_path/"shards";root.mkdir()
    rows=[]
    for mode in MODES:
        rows.append(dict(index=0,seed=SEED_BASE,cohort="nominal",mode=mode,
            decisions=2,contact_samples=0,trial_task_proxy_pass=True,
            retreats=0,hold_decisions=int(mode==MODES[1]),min_gap_mm=12.,
            reference_audit_pass=True,deadline_misses=0))
    (root/"trials.json").write_text(json.dumps(rows))
    with (root/"timing.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["index","cohort","mode","decision","ms"])
        for mode in MODES:
            for k in range(2): w.writerow([0,"nominal",mode,k,1.])
    out=tmp_path/"out"
    aggregate(root,out,expected=1,modes=MODES,seed_base=SEED_BASE)
    a=json.loads((out/"summary.json").read_text())["cohorts"]["nominal"][MODES[1]]
    assert a["fallback_fraction"]==.5 and not a["acceptance_checks"]["fallback"]
    with (root/"timing.csv").open("a") as f: f.write(f"0,nominal,{MODES[1]},0,1.0\n")
    with pytest.raises(ValueError,match="duplicate decision"): aggregate(root,out,expected=1,modes=MODES,seed_base=SEED_BASE)

def test_native_nominal_reference_audit():
    pytest.importorskip("mujoco")
    assert reference_audit(scenario(0))>=10.
