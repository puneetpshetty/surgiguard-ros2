"""Continuous-valued, two-stage nonlinear reference MPC in native MuJoCo.

Offline research only. Four independently optimized axes per stage; sampled
collision constraints and saturated inner-loop control, not clinical safety.
"""
import argparse
import json
from functools import partial
from pathlib import Path
from time import perf_counter

import numpy as np

from surgiguard.dynamic_dual import setup, gaps, move_obstacle, obstacle_contacts, render, summarize
from surgiguard.dual_articulated import home, step, cross_contacts, NAMES
from surgiguard.multiaxis_dual import expanded_candidates
from surgiguard.predictive_dual import HOME_PAIR, CONTROL_STEPS, desired_at
from surgiguard.optimized_dual import Geometry, THRESHOLD
from surgiguard.swept_dual import interval_bound
from surgiguard.deadline_dual import (
    choose_budgeted, budget_forecast, BUDGET_S, retreat_reference,
)

MODES = ("deadline_aware", "continuous_mpc")
AXES = np.array([0, 2, 7, 9])
LOW = np.array([-1., .045, -1., .045])
HIGH = np.array([1., .16, 1., .16])
SPAN = HIGH-LOW
STAGES = 2
STAGE_STEPS = 50
SAMPLE_STEPS = 10
MAX_EVAL = 40
MAX_ITER = 5
TOL = 1e-9


def encode(plan):
    p = np.asarray(plan, float)
    if p.shape != (STAGES,14) or not np.isfinite(p).all():
        raise ValueError("invalid plan")
    return np.clip((p[:,AXES]-LOW)/SPAN,0.,1.).ravel()


def decode(z, template):
    z = np.asarray(z,float)
    template = np.asarray(template,float)
    if z.shape != (STAGES*len(AXES),) or template.shape != (STAGES,14):
        raise ValueError("invalid decision dimensions")
    if not np.isfinite(z).all() or not np.isfinite(template).all() or np.any(z < -TOL) or np.any(z > 1+TOL):
        raise ValueError("decision outside box")
    q = template.copy()
    q[:,AXES] = LOW+np.clip(z,0.,1.).reshape(STAGES,-1)*SPAN
    return q


def cost(z, desired_z):
    """Reference-tracking objective and deviation-change regularization."""
    d = (np.asarray(z,float)-np.asarray(desired_z,float)).reshape(STAGES,-1)
    return float(np.sum(d*d)+.05*np.sum(np.diff(d,axis=0)**2))


def rollout(mj,m,live,scratch,geo,plan,fixture,stage_steps=STAGE_STEPS):
    """Complete native rollout, retaining per-interval pair and obstacle bounds."""
    if stage_steps < 1 or stage_steps % SAMPLE_STEPS:
        raise ValueError("stage must contain whole sampling intervals")
    plan = np.asarray(plan,float)
    if plan.shape != (STAGES,14) or not np.isfinite(plan).all():
        raise ValueError("invalid plan")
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
    center = scratch.mocap_pos[0].copy()
    constraints = [inter,obs]
    for q in plan:
        for k in range(stage_steps):
            move_obstacle(scratch,scratch.time+m.opt.timestep,fixture)
            step(mj,m,scratch,q)
            if (k+1)%SAMPLE_STEPS==0:
                ni,no = geo.gaps(scratch)
                travel = float(np.linalg.norm(scratch.mocap_pos[0]-center))
                constraints.extend((min(ni,interval_bound(prev,scratch.qpos,inter,ni)),
                                    min(no,interval_bound(prev,scratch.qpos,obs,no)-travel)))
                prev,inter,obs = scratch.qpos.copy(),ni,no
                center = scratch.mocap_pos[0].copy()
    arr = np.asarray(constraints)
    if not np.isfinite(arr).all():
        raise ValueError("nonfinite constraints")
    return arr


class EvaluationLimit(Exception):
    pass


def solve_continuous(evaluate,template,warm=None,max_eval=MAX_EVAL,max_iter=MAX_ITER):
    """SLSQP over 8 continuous coordinates, independently check all accepted plans.

    Cache complete native evaluations. Retain best actually feasible iterate,
    even if solver termination is unsuccessful. No feasible iterate -> explicitly
    unresolved best fully evaluated plan; never accept a partial forecast.
    """
    from scipy.optimize import minimize
    if max_eval<2:
        raise ValueError("evaluation budget too small")
    target = encode(template)
    retreat = np.tile(retreat_reference(),(STAGES,1))
    seeds = [target,encode(retreat)]
    if warm is not None:
        seeds.insert(1,encode(warm))
    cache = {}
    feasible = None
    best_gap = None

    def assess(z):
        nonlocal feasible,best_gap
        z = np.asarray(z,float)
        key = z.tobytes()
        if key in cache:
            return cache[key]
        if len(cache)>=max_eval:
            raise EvaluationLimit
        plan = decode(z,template)
        bounds = np.asarray(evaluate(plan),float)
        if bounds.ndim!=1 or not len(bounds) or not np.isfinite(bounds).all():
            raise ValueError("invalid native bounds")
        gap = float(bounds.min())
        obj = cost(z,target)
        item = (z.copy(),plan,gap,obj)
        if best_gap is None or gap>best_gap[2] or (gap==best_gap[2] and obj<best_gap[3]):
            best_gap = item
        if gap>=THRESHOLD and (feasible is None or obj<feasible[3]):
            feasible = item
        cache[key] = bounds
        return bounds

    for seed in seeds:
        if len(cache)>=max_eval:
            break
        assess(seed)
    status = 0
    # If desired is feasible it globally minimizes the nonnegative reference cost.
    if feasible is None or feasible[3]>1e-14:
        x0 = (feasible if feasible is not None else best_gap)[0]
        try:
            result = minimize(lambda z:cost(z,target),x0,method="SLSQP",
                bounds=[(0.,1.)]*len(x0),
                constraints=[{"type":"ineq","fun":lambda z:assess(z)-THRESHOLD}],
                options={"maxiter":max_iter,"ftol":1e-6,"eps":1e-3,"disp":False})
            status = int(result.status)
            assess(np.clip(result.x,0.,1.))
        except EvaluationLimit:
            status = -10
    selected = feasible if feasible is not None else best_gap
    return selected[1].copy(),selected[2],feasible is None,len(cache),status,selected[3]


def experiment(fixture="offset",frame=None,duration=4.,stats=None):
    mj,m,groups,obstacle = setup()
    geo = Geometry(mj,m,groups,obstacle)
    states = [home(mj,m),home(mj,m)]
    scratch = mj.MjData(m)
    held = [HOME_PAIR.copy(),HOME_PAIR.copy()]
    rows,records = [[],[]],[[],[]]
    decisions = [(0.,0.,False,0.),(0.,0.,False,0.)]
    warm = None
    dt = float(m.opt.timestep)
    for d in states:
        move_obstacle(d,0.,fixture)
        mj.mj_forward(m,d)
    for k in range(round(duration/dt)):
        for i,d in enumerate(states):
            desired = desired_at(d.time+dt,"offset")
            if k%CONTROL_STEPS==0:
                start = perf_counter()
                if i:
                    template = np.stack([desired,desired_at(d.time+STAGE_STEPS*dt+dt,"offset")])
                    plan,score,unresolved,neval,status,obj = solve_continuous(
                        lambda p:rollout(mj,m,d,scratch,geo,p,fixture),template,warm)
                    q = plan[0].copy()
                    warm = plan.copy()
                    index = 1. if not unresolved else -1.
                    work = (neval,status,obj,0.)
                else:
                    deadline = start+BUDGET_S
                    result,w = choose_budgeted(expanded_candidates(desired,fixture),
                        lambda q,b,lim:budget_forecast(mj,m,d,scratch,geo,q,fixture,b,deadline,lim),
                        deadline)
                    index,q,score,unresolved = result
                    work = (w[1],0.,0.,float(w[4]))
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
    out,media = Path("results/continuous_mpc"),Path("media/continuous_mpc")
    out.mkdir(parents=True,exist_ok=True)
    media.mkdir(parents=True,exist_ok=True)
    header = ["time_s","arm_contacts","arm_force_n","obstacle_contacts","obstacle_force_n","arm_gap_m","obstacle_gap_m","candidate_id","forecast_m","unresolved","decision_ms","obstacle_x","obstacle_y","obstacle_z"]+[f"{p}_{n}" for p in ("desired","applied","position") for n in NAMES]
    result = {}
    for fixture in ("offset","crossing"):
        stats = []
        run = partial(experiment,fixture=fixture,stats=stats)
        rows = render(media/"v0.25.0_continuous_mpc.mp4",run=run,mode_labels=MODES,version="v0.25") if fixture=="offset" and not args.no_video else run()
        result[fixture] = summarize(rows,MODES)
        for i,mode in enumerate(MODES):
            w = stats[i]
            result[fixture][mode].update({
                "complete_forecasts":int(w[:,1].sum()),
                "nonzero_solver_status_decisions":int(np.count_nonzero(w[:,2])),
                "retreat_fallback_decisions":int(w[:,4].sum()),
                "insertion_rmse_mm":float(1000*np.sqrt(np.mean((rows[i,:, [16,23]]-rows[i,:, [44,51]])**2)))
            })
            np.savetxt(out/f"{fixture}_{mode}.csv",rows[i],delimiter=",",header=",".join(header),comments="")
            np.savetxt(out/f"{fixture}_{mode}_work.csv",w,delimiter=",",header="time_s,complete_forecasts,solver_status,objective,retreat_fallback,decision_ms",comments="")
    payload = {"scope":"synthetic two-stage continuous reference MPC; oracle obstacle, sampled constraints, no hard deadline guarantee",
               "decision_variables":8,"horizon_ms":200,"replan_period_ms":20,
               "threshold_mm":1000*THRESHOLD,"max_evaluations":MAX_EVAL,"fixtures":result}
    (out/"summary.json").write_text(json.dumps(payload,indent=2)+"\n")
    print(json.dumps(payload))


if __name__=="__main__":
    main()
