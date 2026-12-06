"""Deadline-aware native reference governor; synthetic simulation only.

A partial prediction is never treated as a feasible completed forecast. The
fallback is a bounded retreat reference, not a certified emergency stop.
"""
import argparse
import json
from functools import partial
from pathlib import Path
from time import perf_counter

import numpy as np

from surgiguard.dynamic_dual import setup, gaps, move_obstacle, obstacle_contacts, render, summarize
from surgiguard.dual_articulated import home, step, cross_contacts, NAMES
from surgiguard.multiaxis_dual import expanded_candidates, INSERTION_MIN
from surgiguard.predictive_dual import HOME_PAIR, CONTROL_STEPS, HORIZON_STEPS, PREDICT_SAMPLE_STEPS, desired_at
from surgiguard.optimized_dual import Geometry, fast_forecast, select_fast, THRESHOLD, prune_allowed
from surgiguard.swept_dual import interval_bound

MODES = ("unbudgeted", "deadline_aware")
BUDGET_S = .017
MAX_STEPS = 240


def retreat_reference():
    q = HOME_PAIR.copy()
    q[[2,9]] = INSERTION_MIN
    return q


def budget_forecast(mj,m,live,scratch,geo,q,fixture,incumbent,deadline,limit,clock=perf_counter):
    """Return score, steps, disposition: complete, dominated, or interrupted."""
    mj.mj_resetData(m,scratch)
    scratch.qpos[:] = live.qpos
    scratch.qvel[:] = live.qvel
    scratch.ctrl[:] = live.ctrl
    scratch.qacc_warmstart[:] = live.qacc_warmstart
    scratch.time = live.time
    move_obstacle(scratch,scratch.time,fixture)
    mj.mj_forward(m,scratch)
    prev = scratch.qpos.copy()
    inter,obs = geo.gaps(scratch)
    worst = min(inter,obs)
    center = scratch.mocap_pos[0].copy()
    for k in range(HORIZON_STEPS):
        if k>=limit or clock()>=deadline:
            return worst,k,"interrupted"
        move_obstacle(scratch,scratch.time+m.opt.timestep,fixture)
        step(mj,m,scratch,q)
        if (k+1)%PREDICT_SAMPLE_STEPS==0 or k+1==HORIZON_STEPS:
            ni,no = geo.gaps(scratch)
            travel = float(np.linalg.norm(scratch.mocap_pos[0]-center))
            bound = min(interval_bound(prev,scratch.qpos,inter,ni),
                        interval_bound(prev,scratch.qpos,obs,no)-travel)
            worst = min(worst,bound,ni,no)
            if prune_allowed(worst,incumbent):
                return worst,k+1,"dominated"
            prev,inter,obs = scratch.qpos.copy(),ni,no
            center = scratch.mocap_pos[0].copy()
    return worst,HORIZON_STEPS,"complete"


def choose_budgeted(options,evaluate,deadline,max_steps=MAX_STEPS,clock=perf_counter):
    """Reserve first complete retreat forecast; reject incomplete candidates."""
    remaining = max_steps
    best = None
    completed = 0
    pruned = 0
    interrupted = False
    # Evaluate retreat first so a feasible incumbent exists even if search
    # expires. If it fails or is interrupted, fallback remains explicitly unverified.
    retreat = retreat_reference()
    score,used,status = evaluate(retreat,None,remaining)
    remaining -= used
    if status=="complete":
        best = (-2.,retreat,score,score<THRESHOLD)
        completed += 1
    elif status=="interrupted":
        interrupted = True
    for index,q in options:
        if remaining<=0 or clock()>=deadline:
            interrupted = True
            break
        score,used,status = evaluate(q,None if best is None else best[2],remaining)
        remaining -= used
        if status=="interrupted":
            interrupted = True
            break
        if status=="dominated":
            pruned += 1
            continue
        if status!="complete" or not np.isfinite(score):
            raise ValueError("invalid forecast result")
        completed += 1
        if score>=THRESHOLD:
            return (index,q,score,False),(max_steps-remaining,completed,pruned,False,False)
        if best is None or score>best[2]:
            best = (index,q,score,True)
    if best is None:
        # Finite placeholder telemetry is explicitly marked unresolved.
        best = (-3.,retreat,-1.,True)
    return best,(max_steps-remaining,completed,pruned,interrupted,best[0] in (-2.,-3.))


def experiment(fixture="offset",frame=None,duration=4.,stats=None):
    mj,m,groups,obstacle = setup()
    geo = Geometry(mj,m,groups,obstacle)
    states = [home(mj,m),home(mj,m)]
    scratch = mj.MjData(m)
    held = [HOME_PAIR.copy(),HOME_PAIR.copy()]
    rows,records = [[],[]],[[],[]]
    decisions = [(0.,0.,False,0.),(0.,0.,False,0.)]
    dt = float(m.opt.timestep)
    for d in states:
        move_obstacle(d,0.,fixture)
        mj.mj_forward(m,d)
    for k in range(round(duration/dt)):
        for i,d in enumerate(states):
            desired = desired_at(d.time+dt,"offset")
            if k%CONTROL_STEPS==0:
                start = perf_counter()
                opts = expanded_candidates(desired,fixture)
                if i:
                    deadline = start+BUDGET_S
                    result,work = choose_budgeted(opts,
                        lambda q,b,lim:budget_forecast(mj,m,d,scratch,geo,q,fixture,b,deadline,lim),
                        deadline)
                else:
                    result,w = select_fast(opts,lambda q,b:fast_forecast(mj,m,d,scratch,geo,q,fixture,b))
                    work = (w[0],w[2]-w[1],w[1],False,False)
                index,q,score,unresolved = result
                elapsed = (perf_counter()-start)*1000
                held[i] = q
                decisions[i] = (index,score,unresolved,elapsed)
                records[i].append([d.time,*work,elapsed])
            move_obstacle(d,d.time+dt,fixture)
            step(mj,m,d,held[i])
            n,f = cross_contacts(mj,m,d,groups)
            on,of = obstacle_contacts(mj,m,d,obstacle)
            inter,obs = gaps(mj,m,d,groups,obstacle)
            index,score,unresolved,ms = decisions[i]
            rows[i].append([d.time,n,f,on,of,inter,obs,index,score,float(unresolved),ms,
                            *d.mocap_pos[0],*desired,*held[i],*d.qpos])
        if frame is not None and k%20==19:
            frame(m,states,[r[-1] for r in rows])
    if stats is not None:
        stats.extend(np.asarray(r) for r in records)
    return np.asarray(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--no-video",action="store_true")
    args = p.parse_args()
    out,media = Path("results/deadline_dual"),Path("media/deadline_dual")
    out.mkdir(parents=True,exist_ok=True)
    media.mkdir(parents=True,exist_ok=True)
    header = ["time_s","arm_contacts","arm_force_n","obstacle_contacts","obstacle_force_n","arm_gap_m","obstacle_gap_m","candidate_id","forecast_m","unresolved","decision_ms","obstacle_x","obstacle_y","obstacle_z"]+[f"{p}_{n}" for p in ("desired","applied","position") for n in NAMES]
    result = {}
    for fixture in ("offset","crossing"):
        stats = []
        run = partial(experiment,fixture=fixture,stats=stats)
        rows = render(media/"v0.24.0_deadline_dual.mp4",run=run,mode_labels=MODES,version="v0.24") if fixture=="offset" and not args.no_video else run()
        result[fixture] = summarize(rows,MODES)
        for i,mode in enumerate(MODES):
            w = stats[i]
            result[fixture][mode].update({
                "forecast_steps":int(w[:,1].sum()),"max_steps_per_decision":int(w[:,1].max()),
                "interrupted_decisions":int(w[:,4].sum()),"retreat_fallback_decisions":int(w[:,5].sum()),
                "insertion_rmse_mm":float(1000*np.sqrt(np.mean((rows[i,:, [16,23]]-rows[i,:, [44,51]])**2)))
            })
            np.savetxt(out/f"{fixture}_{mode}.csv",rows[i],delimiter=",",header=",".join(header),comments="")
            np.savetxt(out/f"{fixture}_{mode}_work.csv",w,delimiter=",",header="time_s,forecast_steps,completed,pruned,interrupted,retreat_fallback,decision_ms",comments="")
    payload = {"scope":"synthetic soft wall-clock deadline; no certified stop or real-time guarantee",
               "search_budget_ms":1000*BUDGET_S,"max_steps":MAX_STEPS,"fixtures":result}
    (out/"summary.json").write_text(json.dumps(payload,indent=2)+"\n")
    print(json.dumps(payload))


if __name__=="__main__":
    main()
