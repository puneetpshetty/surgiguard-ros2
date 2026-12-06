"""Preregistered seeded native validation, offline synthetic research only."""
import argparse
import csv
import json
from dataclasses import dataclass, asdict
from functools import partial
from pathlib import Path

import numpy as np
from surgiguard.challenge_dual import experiment, metrics, setup, MultiGeometry, MODES
from surgiguard.dual_articulated import home
from surgiguard.dynamic_dual import render
from surgiguard.predictive_dual import HOME_PAIR, desired_at

N_PAIRS = 500
SHARDS = 10
SEED_BASE = 100000
DURATION = 4.
MARGIN_MM = 10.
TRACKING_TARGET = .95
DEADLINE_MS = 20.
RETREAT_TARGET = .05


@dataclass(frozen=True)
class Scenario:
    index: int
    seed: int
    cohort: str
    yaw: float
    insertion: float
    phase: float
    shift_x: float
    shift_z: float
    damping: float
    actuator: float
    lag: float
    noise: float
    dropout_start: float
    dropout_duration: float
    pulse: float

    def desired(self,t):
        q = desired_at(t,"offset")
        q[[0,7]] *= self.yaw
        q[[2,9]] = HOME_PAIR[[2,9]]+self.insertion*(q[[2,9]]-HOME_PAIR[[2,9]])
        q[[1,8,3,10,4,11]] *= self.yaw
        return q

    def centers(self,t):
        phase = 2*np.pi*t/4+self.phase
        e = (1-np.cos(phase))/2
        if self.cohort=="nominal":
            # Independently designed low-threat reference cohort; no
            # classification using candidate controller outcomes.
            return np.array([[-.035+self.shift_x,.155-.012*e,.145+self.shift_z],
                             [.035+self.shift_x,-.155+.012*e,.135+self.shift_z]])
        p = max(0.,1.-abs(t-(self.dropout_start+.5*self.dropout_duration))/.25)
        return np.array([[-.035+self.shift_x,.09*(1-e),.145+self.shift_z],
                         [.035+self.shift_x,-.085*(1-e)+self.pulse*p,.135+self.shift_z+.012*np.sin(phase)]])

    def available(self,t):
        return not (self.dropout_start<=t<self.dropout_start+self.dropout_duration)


def scenario(index,*,seed_base=SEED_BASE,population=N_PAIRS):
    if not 0<=index<population:
        raise ValueError("index outside registered population")
    seed=seed_base+index
    rng=np.random.default_rng(seed)
    nominal=index%2==0
    return Scenario(index,seed,"nominal" if nominal else "adverse",
        float(rng.uniform(.08,.20) if nominal else rng.uniform(.65,1.)),
        float(rng.uniform(.08,.2) if nominal else rng.uniform(.7,1.)),
        float(rng.uniform(-.3,.3)),float(rng.uniform(-.007,.007)),float(rng.uniform(-.008,.008)),
        float(rng.uniform(1.,1.1) if nominal else rng.uniform(1.1,1.3)),
        float(rng.uniform(.95,1.) if nominal else rng.uniform(.80,.95)),
        float(rng.uniform(.01,.04) if nominal else rng.uniform(.04,.10)),
        float(rng.uniform(.25,.75) if nominal else rng.uniform(.8,1.5)),
        float(rng.uniform(1.2,1.8)),0. if nominal else float(rng.uniform(.12,.35)),
        0. if nominal else float(rng.uniform(.015,.045)))


def reference_audit(sc):
    """Independent geometric audit of prescribed reference, not dynamic proof."""
    mj,m,groups,obs=setup()
    d=home(mj,m)
    geo=MultiGeometry(mj,m,groups,obs)
    worst=np.inf
    for t in np.linspace(0,DURATION,201):
        d.qpos[:]=sc.desired(t)
        d.mocap_pos[:]=sc.centers(t)
        mj.mj_forward(m,d)
        worst=min(worst,float(geo.gaps(d).min()))
    return 1000*worst


def wilson(success,n,z=1.95996398454):
    if n<=0 or not 0<=success<=n:
        raise ValueError("invalid binomial counts")
    p=success/n
    denom=1+z*z/n
    mid=(p+z*z/(2*n))/denom
    half=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/denom
    return [max(0.,float(mid-half)),min(1.,float(mid+half))]


def trial(sc,frame=None,*,policies=("fixed_age","retreat"),modes=MODES):
    audit=reference_audit(sc)
    stats=[]
    rows=experiment(seed=sc.seed,scenario=sc,duration=DURATION,stats=stats,frame=frame,policies=policies)
    result=metrics(rows,stats,modes)
    records=[]
    timing=[]
    for i,mode in enumerate(modes):
        r,w=rows[i],stats[i]
        ncontact=int(np.count_nonzero((r[:,1]>0)|(r[:,3]>0)))
        min_gap=float(1000*np.minimum(r[:,5],r[:,6]).min())
        track=result[mode]["tracking_tolerance_fraction"]
        rec={**asdict(sc),"mode":mode,"reference_min_gap_mm":audit,
             "reference_audit_pass":audit>=MARGIN_MM,"contact_samples":ncontact,
             "min_gap_mm":min_gap,"tracking_fraction":track,
             "trial_task_proxy_pass":bool(ncontact==0 and min_gap>=MARGIN_MM and track>=TRACKING_TARGET),
             "decisions":len(w),"retreats":int(w[:,3].sum()),"stale_fallbacks":int(w[:,7].sum()),"hold_decisions":int(np.count_nonzero(r[::10,7]==-4)),
             "risk_decisions":int(np.count_nonzero(r[::10,7]<=-10)),
             "fallback_decisions":int(np.count_nonzero((w[:,3]>0)|(w[:,7]>0))),
             "deadline_misses":int(np.count_nonzero(w[:,4]>=DEADLINE_MS)),
             "p99_ms":float(np.percentile(w[:,4],99)),
             "unresolved_samples":int(np.count_nonzero(r[:,9]))}
        records.append(rec)
        timing.extend((sc.index,sc.cohort,mode,k,float(ms)) for k,ms in enumerate(w[:,4]))
    return records,timing


def write_shard(out,shard):
    out.mkdir(parents=True,exist_ok=True)
    records=[]
    timing=[]
    for i in range(shard,N_PAIRS,SHARDS):
        sc=scenario(i)
        r,w=trial(sc)
        records.extend(r);timing.extend(w)
        # Durable progress within the artifact directory.
        (out/"trials.json").write_text(json.dumps(records,indent=2)+"\n")
        with (out/"timing.csv").open("w",newline="") as f:
            writer=csv.writer(f);writer.writerow(["index","cohort","mode","decision","ms"]);writer.writerows(timing)
        print(json.dumps({"index":i,"cohort":sc.cohort,"completed_pairs":len(records)//2}),flush=True)


def aggregate(root,out,expected=N_PAIRS,*,modes=MODES,seed_base=SEED_BASE):
    records=[];timing=[]
    for p in sorted(root.rglob("trials.json")):
        records.extend(json.loads(p.read_text()))
        with (p.parent/"timing.csv").open(newline="") as f:
            timing.extend(csv.DictReader(f))
    keys=[(r["index"],r["mode"]) for r in records]
    expected_keys={(i,m) for i in range(expected) for m in modes}
    if len(keys)!=len(set(keys)) or set(keys)!=expected_keys:
        raise ValueError("incomplete or duplicate registered trial set")
    # Reject incorrect scenario metadata or missing/duplicate timing records.
    for r in records:
        if r["seed"]!=seed_base+r["index"] or r["cohort"]!=("nominal" if r["index"]%2==0 else "adverse"):
            raise ValueError("incorrect registered scenario identity")
    timing_keys=[(int(r["index"]),r["mode"],int(r["decision"])) for r in timing]
    expected_timing={(r["index"],r["mode"],k) for r in records for k in range(r["decisions"])}
    if len(timing_keys)!=len(set(timing_keys)) or set(timing_keys)!=expected_timing:
        raise ValueError("incomplete or duplicate decision records")
    for r in timing:
        if not np.isfinite(float(r["ms"])) or float(r["ms"])<0 or r["cohort"]!=("nominal" if int(r["index"])%2==0 else "adverse"):
            raise ValueError("invalid timing record")
    output={}
    for cohort in ("nominal","adverse"):
        output[cohort]={}
        for mode in modes:
            rows=[r for r in records if r["cohort"]==cohort and r["mode"]==mode]
            if not rows: continue
            t=[float(r["ms"]) for r in timing if r["cohort"]==cohort and r["mode"]==mode]
            n=len(rows); decisions=sum(r["decisions"] for r in rows)
            if len(t)!=decisions: raise ValueError("incomplete decision timing")
            hits=sum(r["contact_samples"]>0 for r in rows)
            passed=sum(r["trial_task_proxy_pass"] for r in rows)
            retreat=sum(r["retreats"] for r in rows)/decisions
            hold=sum(r.get("hold_decisions",0) for r in rows)/decisions
            fallback=sum(r.get("fallback_decisions",r["retreats"]+r.get("hold_decisions",0)) for r in rows)/decisions
            risk=sum(r.get("risk_decisions",0) for r in rows)/decisions
            p99=float(np.percentile(t,99))
            clearance=min(r["min_gap_mm"] for r in rows)
            audit=sum(r["reference_audit_pass"] for r in rows)
            output[cohort][mode]={"pairs":n,"trials_with_contact":hits,
                "contact_trial_rate_wilson95":wilson(hits,n),"task_proxy_passes":passed,
                "task_proxy_rate_wilson95":wilson(passed,n),
                "reference_audit_passes":audit,"min_clearance_mm":clearance,
                "p99_decision_ms":p99,"retreat_fraction":retreat,"hold_fraction":hold,"risk_fraction":risk,"fallback_fraction":fallback,
                "deadline_misses":sum(r["deadline_misses"] for r in rows),
                "acceptance_checks":{"zero_contacts":hits==0,"clearance":clearance>=MARGIN_MM,
                    "p99":p99<DEADLINE_MS,"task_proxy":passed/n>=TRACKING_TARGET,
                    "retreat":retreat<RETREAT_TARGET,"fallback":fallback<RETREAT_TARGET,"reference_audit":audit==n}}
        # Paired contact outcomes, not independent unpaired proportions.
        by={(r["index"],r["mode"]):r for r in records if r["cohort"]==cohort}
        ids=sorted({k[0] for k in by})
        output[cohort]["paired_contact_discordance"]={
            "baseline_only":sum(by[i,modes[0]]["contact_samples"]>0 and by[i,modes[1]]["contact_samples"]==0 for i in ids),
            "challenger_only":sum(by[i,modes[1]]["contact_samples"]>0 and by[i,modes[0]]["contact_samples"]==0 for i in ids)}
    out.mkdir(parents=True,exist_ok=True)
    payload={"scope":"synthetic held-out registered scenarios; timing-dependent control; reference audit not dynamic proof",
             "registered_pairs":expected,"completed_pairs":len(records)//2,"seed_base":seed_base,"modes":list(modes),
             "cohorts":output}
    (out/"summary.json").write_text(json.dumps(payload,indent=2)+"\n")
    (out/"all_trials.json").write_text(json.dumps(records,indent=2)+"\n")
    print(json.dumps(payload))


def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="cmd",required=True)
    s=sub.add_parser("shard");s.add_argument("--index",type=int,choices=range(SHARDS),required=True);s.add_argument("--out",type=Path,required=True)
    a=sub.add_parser("aggregate");a.add_argument("--root",type=Path,required=True);a.add_argument("--out",type=Path,required=True)
    v=sub.add_parser("video");v.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    if args.cmd=="shard": write_shard(args.out,args.index)
    elif args.cmd=="aggregate": aggregate(args.root,args.out)
    else:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        sc=scenario(1)
        render(args.out,run=partial(experiment,seed=sc.seed,scenario=sc,duration=DURATION),mode_labels=MODES,version="v0.29")


if __name__=="__main__":
    main()
