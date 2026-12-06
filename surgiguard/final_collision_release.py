"""Scoped synthetic collision-avoidance research release gate.

Preserve all failed historical cohorts. Passing finite benchmarks is not a
universal safety or real-time claim.
"""
import argparse
import json
import math
from pathlib import Path
from surgiguard.collision_release import audit as audit_reference

EXPECTED={"rc5":(16,"governed_detour"),"rc6":(12,"window_governed_detour"),"rc7":(12,"window_governed_detour")}

def audit(reference,goals):
    ref=audit_reference(reference)
    studies=goals["studies"]
    if len(studies)!=len(EXPECTED) or {s["label"] for s in studies}!=set(EXPECTED):
        raise ValueError("missing or duplicate goal study")
    results={};pairs=0
    for s in studies:
        label=s["label"];n,mode=EXPECTED[label];data=s["summary"]
        if data["registered_pairs"]!=2*n or data["completed_pairs"]!=2*n:
            raise ValueError("incomplete goal population")
        if set(data["cohorts"])!={"moving","dropout"}:
            raise ValueError("wrong goal cohorts")
        pairs+=2*n;results[label]={}
        for c,block in data["cohorts"].items():
            if set(block)!={"open_loop_detour",mode}:
                raise ValueError("wrong goal policies")
            for key,row in block.items():
                if row["episodes"]!=n:
                    raise ValueError("wrong goal cohort size")
                for k in ("witness_passes","contact_episodes","goal_reached","clearance_goal_success"):
                    if type(row[k]) is not int or not 0<=row[k]<=n:
                        raise ValueError("invalid goal count")
                if row["clearance_goal_success"]>min(row["goal_reached"],n-row["contact_episodes"]):
                    raise ValueError("inconsistent goal success count")
                if not math.isfinite(row["minimum_gap_mm"]):
                    raise ValueError("invalid gap")
            a,b=block["open_loop_detour"],block[mode]
            if a["witness_passes"]!=b["witness_passes"]:
                raise ValueError("paired witness mismatch")
            if label in ("rc5","rc6") and b["witness_passes"]!=0:
                raise ValueError("historical witness failures must be retained")
            if not math.isfinite(b["p99_ms"]) or b["p99_ms"]<0:
                raise ValueError("invalid timing")
            if type(b["deadline_misses"]) is not int or not 0<=b["deadline_misses"]<=800*n:
                raise ValueError("invalid deadline miss count")
            checks={"all_witnesses_audited":b["witness_passes"]==n,
                    "zero_contacts":b["contact_episodes"]==0,
                    "clearance_goal_success_rate":b["clearance_goal_success"]/n>=.95,
                    "p99":b["p99_ms"]<20.}
            if b["checks"]!=checks:
                raise ValueError("inconsistent recorded checks")
            # The new benchmark requires every measured episode to retain
            # 10 mm clearance as well as the registered 95% success target.
            results[label][c]={"checks":checks,"all_sampled_clearances":b["minimum_gap_mm"]>=10.,
                "contact_episodes":b["contact_episodes"],"goal_successes":b["clearance_goal_success"],
                "witness_passes":b["witness_passes"],"minimum_gap_mm":b["minimum_gap_mm"],
                "p99_ms":b["p99_ms"],"deadline_misses":b["deadline_misses"],
                "wait_or_retract_fraction":b["wait_or_retract_fraction"],
                "unresolved_fraction":b["unresolved_fraction"]}
    retro=goals["retrospective_witness"]["summary"]
    if retro["completed"]!=56 or type(retro["passed"]) is not int or not 0<=retro["passed"]<=56 or not math.isfinite(retro["minimum_bound_mm"]):
        raise ValueError("invalid retrospective audit")
    retrospective_pass=retro["passed"]==56 and retro["minimum_bound_mm"]>=10.
    prospective_pass=all(all(r["checks"].values()) and r["all_sampled_clearances"] for r in results["rc7"].values())
    return {"scope":"single transient obstruction, original synthetic model, intact local servo sensing; no clinical or unrestricted safety claim",
            "registered_pairs":ref["pairs"]+pairs,"controller_episodes":2*(ref["pairs"]+pairs),
            "physics_samples":ref["pairs"]*2*2000+pairs*2*8000,
            "reference_nominal_pass":ref["nominal_pass"],
            "reference_adverse_pass":ref["adverse_all_pass"],
            "retrospective_witness_pass":retrospective_pass,"prospective_goal_pass":prospective_pass,
            "scoped_research_release_accepted":bool(ref["nominal_pass"] and retrospective_pass and prospective_pass),
            "unrestricted_release_approved":False,"goal_studies":results,
            "limitations":["prior adverse failures and original failed witnesses are retained",
                "deadline misses exist; p99 does not establish hard real-time",
                "local servo availability and observed single obstacle return required",
                "intentional staging wait is not unnecessary retreat; no generic adverse retreat guarantee",
                "geometric witness is not dynamic feasibility or clinical certification"]}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--reference",type=Path,default=Path("results/collision_release/evidence.json"))
    p.add_argument("--goals",type=Path,default=Path("results/collision_release/goal_studies.json"))
    p.add_argument("--out",type=Path)
    p.add_argument("--require-scoped",action="store_true")
    args=p.parse_args()
    result=audit(json.loads(args.reference.read_text()),json.loads(args.goals.read_text()))
    s=json.dumps(result,indent=2)+"\n"
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(s)
    print(s,end="")
    if args.require_scoped and not result["scoped_research_release_accepted"]:raise SystemExit(1)

if __name__=="__main__":main()
