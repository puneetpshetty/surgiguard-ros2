"""Independent risk-ranked fallback versus retreat validation cohort."""
import argparse
import csv
import json
from functools import partial
from math import comb
from pathlib import Path

import numpy as np
from surgiguard.heldout_validation import scenario as registered_scenario, trial, aggregate, DURATION
from surgiguard.challenge_dual import experiment
from surgiguard.dynamic_dual import render

N_PAIRS=100
SHARDS=5
SEED_BASE=300000
POLICIES=("retreat","risk")
MODES=("unconditional_retreat","risk_ranked_fallback")


def scenario(index):
    return registered_scenario(index,seed_base=SEED_BASE,population=N_PAIRS)


def write_shard(out,shard):
    if not 0<=shard<SHARDS:
        raise ValueError("invalid shard")
    out.mkdir(parents=True,exist_ok=True)
    records=[];timing=[]
    for i in range(shard,N_PAIRS,SHARDS):
        r,w=trial(scenario(i),policies=POLICIES,modes=MODES)
        records.extend(r);timing.extend(w)
        (out/"trials.json").write_text(json.dumps(records,indent=2)+"\n")
        with (out/"timing.csv").open("w",newline="") as f:
            writer=csv.writer(f);writer.writerow(["index","cohort","mode","decision","ms"]);writer.writerows(timing)
        print(json.dumps({"index":i,"completed_pairs":len(records)//2}),flush=True)


def exact_discordance_p(a,b):
    """Two-sided exact binomial McNemar test on discordant paired outcomes."""
    if not isinstance(a,int) or not isinstance(b,int) or min(a,b)<0:
        raise ValueError("invalid discordance counts")
    n=a+b
    if n==0:
        return 1.
    return min(1.,2.*sum(comb(n,k) for k in range(min(a,b)+1))/2**n)


def create_report(out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    data=json.loads((out/"summary.json").read_text())
    records=json.loads((out/"all_trials.json").read_text())
    cohorts=data["cohorts"]
    lines=["# Independent risk-ranked fallback validation","",
           f"Completed registered pairs: {data['completed_pairs']}/{data['registered_pairs']}.",
           "Synthetic research; local servo feedback remains available. No certified stop.","",
           "| Cohort | Policy | Contact trials | Worst gap (mm) | p99 (ms) | Tracking proxy passes | Fallback fraction |",
           "|---|---|---:|---:|---:|---:|---:|"]
    for cohort,block in cohorts.items():
        d=block["paired_contact_discordance"]
        d["exact_mcnemar_p"]=exact_discordance_p(d["baseline_only"],d["challenger_only"])
        for mode in MODES:
            r=block[mode]
            lines.append(f"| {cohort} | {mode} | {r['trials_with_contact']}/{r['pairs']} | {r['min_clearance_mm']:.2f} | {r['p99_decision_ms']:.2f} | {r['task_proxy_passes']}/{r['pairs']} | {r['fallback_fraction']:.2%} |")
    lines.extend(["","## Acceptance checks (nominal only)",""])
    for mode in MODES:
        for key,value in cohorts["nominal"][mode]["acceptance_checks"].items():
            lines.append(f"- {mode}: {key}: {'PASS' if value else 'FAIL'}")
    lines.extend(["","## Adverse paired contact comparison","",
        f"Baseline-only contacts: {cohorts['adverse']['paired_contact_discordance']['baseline_only']}; challenger-only contacts: {cohorts['adverse']['paired_contact_discordance']['challenger_only']}.",
        "The exact paired test is descriptive; no post-hoc exclusion or safety guarantee.",
        "Tracking proxy is not clinical task completion. Timing is host-dependent."])
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    (out/"summary.json").write_text(json.dumps(data,indent=2)+"\n")
    with (out/"failure_cases.csv").open("w",newline="") as f:
        fields=["index","seed","cohort","mode","contact_samples","min_gap_mm","tracking_fraction","p99_ms","retreats","hold_decisions","risk_decisions","fallback_decisions","stale_fallbacks","unresolved_samples"]
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");writer.writeheader()
        writer.writerows(r for r in records if not r["trial_task_proxy_pass"] or r["deadline_misses"]>0)
    fig,axes=plt.subplots(2,2,figsize=(10,7),constrained_layout=True)
    for ax,cohort in zip(axes[0],("nominal","adverse")):
        vals=[cohorts[cohort][m]["trials_with_contact"]/cohorts[cohort][m]["pairs"] for m in MODES]
        ax.bar(["Retreat","Risk-ranked"],vals);ax.set_ylim(0,1);ax.set_ylabel("Fraction of trials");ax.set_title(cohort.title()+" — observed contact")
    for ax,cohort in zip(axes[1],("nominal","adverse")):
        values=[[r["min_gap_mm"] for r in records if r["cohort"]==cohort and r["mode"]==m] for m in MODES]
        ax.boxplot(values,tick_labels=["Retreat","Risk-ranked"]);ax.axhline(10,linestyle="--");ax.set_ylabel("Minimum gap (mm)");ax.set_title(cohort.title()+" — clearance")
    fig.suptitle("Independent synthetic dropout fallback validation")
    fig.savefig(out/"validation.png",dpi=160);plt.close(fig)


def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="cmd",required=True)
    s=sub.add_parser("shard");s.add_argument("--index",type=int,choices=range(SHARDS),required=True);s.add_argument("--out",type=Path,required=True)
    a=sub.add_parser("aggregate");a.add_argument("--root",type=Path,required=True);a.add_argument("--out",type=Path,required=True)
    v=sub.add_parser("video");v.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    if args.cmd=="shard": write_shard(args.out,args.index)
    elif args.cmd=="aggregate":
        aggregate(args.root,args.out,expected=N_PAIRS,modes=MODES,seed_base=SEED_BASE)
        create_report(args.out)
    else:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        sc=scenario(1)
        render(args.out,run=partial(experiment,seed=sc.seed,scenario=sc,duration=DURATION,policies=POLICIES),mode_labels=MODES,version="v0.30rc2")


if __name__=="__main__":
    main()
