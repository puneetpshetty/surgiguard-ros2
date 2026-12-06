"""Registered native goal-reaching validation with independent geometric witnesses.

Finite synthetic scenarios with an eventually clearing obstacle. Witnesses use
the fixture schedule offline only; controllers receive delayed measurements.
A sampled geometric witness is not proof of dynamic feasibility.
"""
import argparse
import csv
import json
from dataclasses import dataclass,asdict
from functools import partial
from pathlib import Path

import numpy as np

from surgiguard.goal_detour import fixture,make_plan,schedule,reference_at
from surgiguard.challenge_dual import setup,MultiGeometry
from surgiguard.dual_articulated import home
from surgiguard.dynamic_goal import experiment,metrics,MODES as BASE_MODES
MODES=("open_loop_detour","window_governed_detour")
from surgiguard.dynamic_dual import render
from surgiguard.swept_dual import interval_bound
from surgiguard.heldout_validation import wilson

N_PAIRS=24
SHARDS=4
SEED_BASE=500000
DURATION=16.
WITNESS_DELAY=6.5
WITNESS_DT=.02
MARGIN_MM=10.


@dataclass(frozen=True)
class Scenario:
    index:int
    seed:int
    name:str
    cohort:str
    peak:float
    halfwidth:float
    depth:float
    lag:float
    noise:float
    damping:float
    actuator:float
    dropout_start:float
    dropout_duration:float

    def centers(self,t):
        _,_,_,p=fixture(self.name)
        p[0,2]-=self.depth*np.clip(1-abs(t-self.peak)/self.halfwidth,0.,1.)
        return p

    def available(self,t):
        return not(self.dropout_start<=t<self.dropout_start+self.dropout_duration)


def scenario(index):
    if not 0<=index<N_PAIRS:raise ValueError("unregistered index")
    seed=SEED_BASE+index
    rng=np.random.default_rng(seed)
    fault=(index//2)%2==1
    return Scenario(index,seed,"left_tool" if index%2==0 else "right_tool",
        "dropout" if fault else "moving",float(rng.uniform(3.4,4.2)),
        float(rng.uniform(1.2,1.7)),float(rng.uniform(.035,.055)),
        float(rng.uniform(.025,.055)),float(rng.uniform(.3,.7)),
        float(rng.uniform(1.05,1.15)),float(rng.uniform(.90,1.)),
        float(rng.uniform(2.9,3.5)),float(rng.uniform(.15,.35)) if fault else 0.)


def witness(sc):
    """Audit a predeclared wait-then-detour witness, never used by controller."""
    path,meta=make_plan(sc.name)
    if path is None:return {"status":"no_static_path","minimum_bound_mm":None,"finishes":False}
    times=schedule(path)
    mj,m,groups,obs=setup()
    d=home(mj,m);geo=MultiGeometry(mj,m,groups,obs)
    prev=None;pg=None;pp=None;worst=np.inf
    for t in np.linspace(0,DURATION,round(DURATION/WITNESS_DT)+1):
        q=reference_at(path,times,max(0.,t-WITNESS_DELAY))
        p=sc.centers(t)
        d.qpos[:]=q;d.mocap_pos[:]=p;mj.mj_forward(m,d)
        g=geo.gaps(d)
        worst=min(worst,float(g.min()))
        if prev is not None:
            # Triangle pulse is globally Lipschitz with this speed bound, even
            # if an interval spans a change of direction at the peak.
            travel=np.array([0.,sc.depth/sc.halfwidth*WITNESS_DT,0.])
            b=np.array([interval_bound(prev,q,a,z) for a,z in zip(pg,g)])-travel
            worst=min(worst,float(b.min()))
        prev,pg,pp=q,g,p
    return {"status":"audited","minimum_bound_mm":float(1000*worst),
            "finishes":bool(WITNESS_DELAY+times[-1]<=DURATION),
            "path_duration_s":float(times[-1])}


def trial(sc):
    audit=witness(sc)
    stats={}
    rows=experiment(name=sc.name,seed=sc.seed,fault=sc.cohort,scenario=sc,duration=DURATION,stats=stats,departure_gate=True)
    results=metrics(rows,stats)
    records=[]
    timings=[]
    for i,mode in enumerate(MODES):
        r=results[BASE_MODES[i]]
        rec={**asdict(sc),"mode":mode,"witness":audit,
             "witness_pass":bool(audit["finishes"] and audit["minimum_bound_mm"] is not None and audit["minimum_bound_mm"]>=MARGIN_MM),
             **r,"departure_gate_opened_at_s":stats["departure_gate_opened_at_s"] if i==1 else None}
        records.append(rec)
        if i==1:
            timings.extend((sc.index,k,float(ms)) for k,ms in enumerate(stats["decisions"][:,7]))
    return records,timings


def write_shard(out,index):
    out.mkdir(parents=True,exist_ok=True)
    records=[];timings=[]
    for k in range(index,N_PAIRS,SHARDS):
        r,t=trial(scenario(k));records.extend(r);timings.extend(t)
        (out/"trials.json").write_text(json.dumps(records,indent=2)+"\n")
        with (out/"timing.csv").open("w",newline="") as f:
            w=csv.writer(f);w.writerow(["index","decision","ms"]);w.writerows(timings)
        print(json.dumps({"index":k,"completed_pairs":len(records)//2}),flush=True)


def aggregate(root,out,expected=N_PAIRS):
    records=[];timing=[]
    for p in sorted(root.rglob("trials.json")):
        records.extend(json.loads(p.read_text()))
        with (p.parent/"timing.csv").open() as f:timing.extend(csv.DictReader(f))
    keys=[(r["index"],r["mode"]) for r in records]
    if len(keys)!=len(set(keys)) or set(keys)!={(i,m) for i in range(expected) for m in MODES}:
        raise ValueError("incomplete or duplicate registered population")
    for r in records:
        sc=scenario(r["index"])
        if r["seed"]!=sc.seed or r["cohort"]!=sc.cohort or r["name"]!=sc.name:raise ValueError("incorrect identity")
    decision_count=round(DURATION/.02)
    keys=[(int(t["index"]),int(t["decision"])) for t in timing]
    if len(keys)!=len(set(keys)) or set(keys)!={(i,k) for i in range(expected) for k in range(decision_count)}:
        raise ValueError("incomplete or duplicate timing population")
    ms=np.array([float(t["ms"]) for t in timing])
    if not np.isfinite(ms).all() or np.any(ms<0):raise ValueError("invalid timing")
    out.mkdir(parents=True,exist_ok=True)
    results={}
    for cohort in ("moving","dropout"):
        rows=[r for r in records if r["cohort"]==cohort]
        if not rows:continue
        result={}
        for mode in MODES:
            rr=[r for r in rows if r["mode"]==mode]
            n=len(rr);hits=sum(r["contact_samples"]>0 for r in rr)
            goals=sum(r["goal_reached"] for r in rr)
            success=sum(r["clearance_goal_success"] for r in rr)
            audited=sum(r["witness_pass"] for r in rr)
            result[mode]={"episodes":n,"witness_passes":audited,"contact_episodes":hits,
                "contact_rate_wilson95":wilson(hits,n),"goal_reached":goals,
                "clearance_goal_success":success,"success_rate_wilson95":wilson(success,n),
                "minimum_gap_mm":min(r["min_gap_mm"] for r in rr)}
            if mode==MODES[1]:
                ids={r["index"] for r in rr};t=np.array([float(x["ms"]) for x in timing if int(x["index"]) in ids])
                result[mode].update({"p99_ms":float(np.percentile(t,99)),
                    "deadline_misses":int(np.count_nonzero(t>=20.)),
                    "unresolved_fraction":sum(r["unresolved_decisions"] for r in rr)/len(t),
                    "wait_or_retract_fraction":sum(r["wait_or_retract_decisions"] for r in rr)/len(t),
                    "checks":{"all_witnesses_audited":audited==n,"zero_contacts":hits==0,
                        "clearance_goal_success_rate":success/n>=.95,"p99":float(np.percentile(t,99))<20.}})
        results[cohort]=result
    payload={"scope":"registered observation-gated single-incursion benchmark; independent geometric witness, not dynamic proof",
        "registered_pairs":expected,"completed_pairs":len(records)//2,"cohorts":results}
    (out/"summary.json").write_text(json.dumps(payload,indent=2)+"\n")
    (out/"all_trials.json").write_text(json.dumps(records,indent=2)+"\n")
    with (out/"failure_cases.csv").open("w",newline="") as f:
        fields=["index","seed","cohort","mode","witness_pass","contact_samples","min_gap_mm","goal_reached","clearance_goal_success"]
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader()
        w.writerows(r for r in records if not r["clearance_goal_success"] or not r["witness_pass"])
    print(json.dumps(payload))


def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="cmd",required=True)
    s=sub.add_parser("shard");s.add_argument("--index",type=int,choices=range(SHARDS),required=True);s.add_argument("--out",type=Path,required=True)
    a=sub.add_parser("aggregate");a.add_argument("--root",type=Path,required=True);a.add_argument("--out",type=Path,required=True)
    v=sub.add_parser("video");v.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    if args.cmd=="shard":write_shard(args.out,args.index)
    elif args.cmd=="aggregate":aggregate(args.root,args.out)
    else:
        sc=scenario(2);args.out.parent.mkdir(parents=True,exist_ok=True)
        render(args.out,run=partial(experiment,name=sc.name,seed=sc.seed,fault=sc.cohort,scenario=sc,duration=DURATION,departure_gate=True),mode_labels=MODES,version="v0.30rc6")


if __name__=="__main__":main()
