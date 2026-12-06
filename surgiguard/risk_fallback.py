"""Budgeted multi-action stale-obstacle fallback; offline synthetic research.

The local servo remains available. Every fallback is unresolved: the short
forecast uses uncertain stale obstacle estimates and is not a safe-stop proof.
"""
import argparse
import json
from functools import partial
from pathlib import Path
from time import perf_counter

import numpy as np
from surgiguard.robust_mpc import BudgetExpired
from surgiguard.deadline_dual import retreat_reference
from surgiguard.predictive_dual import HOME_PAIR

# Two 20 ms stages, evaluated with native dynamics and age-dependent reserve.
STAGE_STEPS = 10
MAX_ACTIONS = 8
ACTION_NAMES = ("local_hold","previous_limited","retract_a","retract_b",
                "retract_both","reduce_yaw","blend_home","retreat")
MODES = ("unconditional_retreat","risk_ranked_fallback")
CASES = (("unexpected_dropout",29),("unexpected_dropout",2901),
         ("unexpected_dropout",2902),("dual_crossing",2903))


def action_options(local,previous,lo,hi):
    """Generate bounded reference alternatives in a deterministic order."""
    q,prev,lo,hi = map(lambda x:np.asarray(x,float),(local,previous,lo,hi))
    if any(x.shape!=(14,) or not np.isfinite(x).all() for x in (q,prev,lo,hi)) or np.any(lo>hi):
        raise ValueError("invalid local joint feedback or limits")
    q=np.clip(q,lo,hi)
    # Limit commanded displacement relative to measured state. Units:
    # angular axes in radians, insertion axes in metres.
    cap=np.array([.06,.05,.012,.05,.05,.05,.05]*2)
    ret=np.clip(retreat_reference(),lo,hi)
    def bounded(x):
        return np.clip(q+np.clip(x-q,-cap,cap),lo,hi)
    options=[q.copy(),bounded(prev)]
    for axes in ([2],[9],[2,9]):
        x=q.copy()
        x[axes]-=.012
        options.append(bounded(x))
    x=q.copy(); x[[0,7]]*=.5
    options.extend([bounded(x),bounded((q+ret)/2),bounded(ret)])
    seen=set()
    for i,x in enumerate(options):
        key=x.tobytes()
        if key not in seen:
            seen.add(key)
            yield i,np.tile(x,(2,1))


def rank_fallback(options,evaluate,deadline,clock=perf_counter,max_actions=MAX_ACTIONS):
    """Choose best completed worst-interval clearance, then terminal clearance.

    Include initial clearance in the diagnostic but rank future intervals
    separately to break ties caused by an already-low initial clearance.
    A partial or late forecast never displaces a completed incumbent.
    """
    if not 1<=max_actions<=MAX_ACTIONS:
        raise ValueError("invalid action budget")
    options=iter(options)
    first=next(options,None)
    if first is None:
        raise ValueError("empty actions")
    from itertools import chain
    best=None
    n=0
    interrupted=False
    for i,plan in chain([first],options):
        if n>=max_actions or clock()>=deadline:
            interrupted=True;break
        try:
            arr=np.asarray(evaluate(plan),float)
        except BudgetExpired:
            interrupted=True;break
        if clock()>=deadline:
            interrupted=True;break
        if arr.ndim!=1 or len(arr)<6 or len(arr)%3 or not np.isfinite(arr).all():
            raise ValueError("invalid completed multi-obstacle forecast")
        n+=1
        mat=arr.reshape(-1,3)
        # All three constraints matter: inter-arm and both obstacle gaps.
        future=float(mat[1:].min())
        terminal=float(mat[-1].min())
        rank=(future,terminal,-i)
        if best is None or rank>best[0]:
            best=(rank,i,plan.copy(),float(mat.min()))
    if best is None:
        return first[1].copy(),-1.,0,interrupted,first[0]
    return best[2],best[3],n,interrupted,best[1]


def main():
    from surgiguard.challenge_dual import experiment, metrics
    from surgiguard.dynamic_dual import render
    p=argparse.ArgumentParser()
    p.add_argument("--no-video",action="store_true")
    args=p.parse_args()
    out,media=Path("results/risk_fallback"),Path("media/risk_fallback")
    out.mkdir(parents=True,exist_ok=True)
    media.mkdir(parents=True,exist_ok=True)
    results={}
    for fixture,seed in CASES:
        stats=[]
        run=partial(experiment,fixture=fixture,seed=seed,stats=stats,policies=("retreat","risk"))
        rows=render(media/"v0.29.3_risk_fallback.mp4",run=run,mode_labels=MODES,version="v0.29.3") if seed==29 and not args.no_video else run()
        result=metrics(rows,stats,MODES)
        for i,mode in enumerate(MODES):
            r,w=rows[i],stats[i]
            hit=(r[:,1]>0)|(r[:,3]>0)
            fallback=w[:,7]>0
            codes=r[::10,7]
            result[mode].update({
                "any_contact_samples":int(hit.sum()),
                "fallback_decisions":int(fallback.sum()),
                "fallback_contact_samples":int(np.count_nonzero(hit & np.repeat(fallback,10)[:len(r)])),
                "fallback_without_completed_forecast":int(np.count_nonzero(fallback & (w[:,1]==0))),
                "action_counts":{name:int(np.count_nonzero(codes==(-10-j))) for j,name in enumerate(ACTION_NAMES)},
                "insertion_rmse_mm":float(1000*np.sqrt(np.mean((r[:,[16,23]]-r[:,[44,51]])**2)))})
            np.savez_compressed(out/f"{fixture}_{seed}_{mode}.npz",physics=r,decisions=w)
        results[f"{fixture}_{seed}"]=result
    payload={"scope":"development fixtures; stale obstacle estimates, local servo feedback, unresolved fallback",
             "fallback_horizon_ms":40,"max_actions":MAX_ACTIONS,"cases":results}
    (out/"summary.json").write_text(json.dumps(payload,indent=2)+"\n")
    print(json.dumps(payload))


if __name__=="__main__":
    main()
