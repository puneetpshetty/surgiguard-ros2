"""Release evidence gate; never equates nominal benchmark success with broad safety."""
import argparse
import json
import math
from pathlib import Path

EXPECTED = {"original": (500,250,("fixed_age_reserve","stale_aware")),
            "independent": (100,50,("unconditional_retreat","local_position_hold")),
            "risk_ranked": (100,50,("unconditional_retreat","risk_ranked_fallback"))}
REQUIRED = ("zero_contacts","clearance","p99","task_proxy","retreat","reference_audit")


def audit(evidence):
    studies=evidence["studies"]
    if len(studies)!=len(EXPECTED) or {s["label"] for s in studies}!=set(EXPECTED):
        raise ValueError("missing or duplicate frozen study")
    result={"pairs":0,"episodes":0,"nominal_episodes":0,"nominal_pass":True,
            "adverse_contact_episodes":0,"adverse_all_pass":True,"studies":{}}
    for study in studies:
        label=study["label"]
        total,n,modes=EXPECTED[label]
        summary=study["summary"]
        if summary["registered_pairs"]!=total or summary["completed_pairs"]!=total:
            raise ValueError("incomplete registered cohort")
        result["pairs"]+=total
        result["episodes"]+=2*total
        result["nominal_episodes"]+=2*n
        groups={}
        for cohort in ("nominal","adverse"):
            groups[cohort]={}
            block=summary["cohorts"][cohort]
            for mode in modes:
                r=block[mode]
                if r["pairs"]!=n:
                    raise ValueError("wrong cohort size")
                hits=r["trials_with_contact"]; tracking=r["task_proxy_passes"]; reference=r["reference_audit_passes"]
                if any(type(x)!=int or not 0<=x<=n for x in (hits,tracking,reference)):
                    raise ValueError("invalid counts")
                gap=r["min_clearance_mm"]; p99=r["p99_decision_ms"]; retreat=r["retreat_fraction"]
                fallback=r.get("fallback_fraction",retreat)
                if not all(math.isfinite(x) for x in (gap,p99,retreat,fallback)) or p99<0 or not 0<=retreat<=fallback<=1:
                    raise ValueError("invalid metrics")
                checks={"zero_contacts":hits==0,"clearance":gap>=10.,"p99":p99<20.,
                        "task_proxy":tracking/n>=.95,"retreat":retreat<.05,"reference_audit":reference==n}
                if "fallback_fraction" in r: checks["fallback"]=fallback<.05
                for k,v in checks.items():
                    if r["acceptance_checks"].get(k)!=v:
                        raise ValueError("inconsistent acceptance check: "+k)
                passed=all(checks.values())
                if cohort=="nominal": result["nominal_pass"] &= passed
                else:
                    result["adverse_all_pass"] &= passed
                    result["adverse_contact_episodes"]+=hits
                groups[cohort][mode]={"pairs":n,"contact_trials":hits,"checks":checks,
                                     "p99_ms":p99,"min_gap_mm":gap,"tracking_passes":tracking,
                                     "retreat_fraction":retreat,"fallback_fraction":fallback}
        result["studies"][label]=groups
    result["nominal_research_release_candidate"]=result["nominal_pass"]
    # Even passing these finite cohorts is not evidence of a certified stop.
    # Adverse fixtures deliberately fail independent reference feasibility.
    result["unrestricted_release_approved"]=False
    result["remaining_blockers"]=["adverse collision failures and infeasible reference paths",
        "risk-ranked fallback adverse validation failures and new integrated-controller validation",
        "task-level replanning for constrained goals and sensor loss",
        "host-dependent timing and model-specific sampled clearance bounds"]
    return result


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--evidence",type=Path,default=Path("results/collision_release/evidence.json"))
    p.add_argument("--out",type=Path)
    p.add_argument("--require-nominal",action="store_true")
    args=p.parse_args()
    result=audit(json.loads(args.evidence.read_text()))
    encoded=json.dumps(result,indent=2)+"\n"
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        args.out.write_text(encoded)
    print(encoded,end="")
    if args.require_nominal and not result["nominal_pass"]: raise SystemExit(1)


if __name__=="__main__":
    main()
