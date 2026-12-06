"""Deadline-aware, imperfect-observation continuous reference MPC, offline only.

Heuristic uncertainty reserve and sampled forecast constraints are not a
certified robust invariant set, physical emergency stop or clinical guarantee.
"""
import argparse
import json
from functools import partial
from pathlib import Path
from time import perf_counter

import numpy as np

from surgiguard.continuous_mpc import encode, decode, cost, STAGES
from surgiguard.deadline_dual import retreat_reference, BUDGET_S
from surgiguard.dynamic_dual import setup, move_obstacle, obstacle_contacts, render, summarize
from surgiguard.dual_articulated import NAMES, home, step, cross_contacts
from surgiguard.optimized_dual import Geometry, THRESHOLD
from surgiguard.predictive_dual import CONTROL_STEPS, HOME_PAIR, desired_at
from surgiguard.swept_dual import interval_bound
from surgiguard.uncertain_dual import observation, noise_stream, reserve

MODES = ("nominal_budgeted_mpc", "reserve_budgeted_mpc")
STAGE_STEPS = 30
SAMPLE_STEPS = 10
MAX_EVAL = 8


class BudgetExpired(Exception):
    """A partial rollout is not a completed candidate."""


def observed_rollout(mj,m,scratch,geo,estimate,plan,t,robust,deadline,
                     clock=perf_counter,stage_steps=STAGE_STEPS):
    if stage_steps < SAMPLE_STEPS or stage_steps % SAMPLE_STEPS:
        raise ValueError("invalid stage length")
    q,v,p,pv,age = estimate
    plan = np.asarray(plan,float)
    if plan.shape != (STAGES,14) or not np.isfinite(plan).all():
        raise ValueError("invalid plan")
    if clock() >= deadline:
        raise BudgetExpired
    mj.mj_resetData(m,scratch)
    scratch.qpos[:] = q
    scratch.qvel[:] = v
    scratch.time = t
    scratch.mocap_pos[0] = p
    mj.mj_forward(m,scratch)
    prev = scratch.qpos.copy()
    inter,obs = geo.gaps(scratch)
    inflation = reserve(age,0.) if robust else 0.
    bounds = [inter-inflation,obs-inflation]
    elapsed = 0.
    speed = np.linalg.norm(pv)
    for ref in plan:
        for k in range(stage_steps):
            if clock() >= deadline:
                raise BudgetExpired
            elapsed += m.opt.timestep
            scratch.mocap_pos[0] = p+elapsed*pv
            step(mj,m,scratch,ref)
            if (k+1)%SAMPLE_STEPS==0:
                ni,no = geo.gaps(scratch)
                travel = speed*SAMPLE_STEPS*m.opt.timestep
                inflation = reserve(age,elapsed) if robust else 0.
                bounds.extend((min(ni,interval_bound(prev,scratch.qpos,inter,ni))-inflation,
                               min(no,interval_bound(prev,scratch.qpos,obs,no)-travel)-inflation))
                prev,inter,obs = scratch.qpos.copy(),ni,no
    if clock() >= deadline:
        raise BudgetExpired
    result = np.asarray(bounds)
    if not np.isfinite(result).all():
        raise ValueError("nonfinite bounds")
    return result


def solve_budgeted(evaluate,template,warm,deadline,clock=perf_counter,max_eval=MAX_EVAL):
    """Anytime constrained solver; only fully checked plans enter incumbents.

    Desired first (global minimum if feasible), previous plan rechecked against
    current estimates, retreat seed, then SLSQP if time remains. The search
    budget includes the solver calls, but is cooperative rather than hard RT.
    """
    from scipy.optimize import minimize
    if max_eval<1:
        raise ValueError("invalid evaluation cap")
    target = encode(template)
    retreat = np.tile(retreat_reference(),(STAGES,1))
    retreat_z = encode(retreat)
    seeds = [target]
    if warm is not None:
        seeds.append(encode(warm))
    seeds.extend([retreat_z,(target+retreat_z)/2])
    cache = {}
    feasible = None
    best = None
    status = 0
    interrupted = False
    def assess(z):
        nonlocal feasible,best
        z = np.clip(np.asarray(z,float),0.,1.)
        if clock()>=deadline:
            raise BudgetExpired
        key = z.tobytes()
        if key in cache:
            return cache[key]
        if len(cache)>=max_eval:
            raise BudgetExpired
        plan = decode(z,template)
        arr = np.asarray(evaluate(plan),float)
        if arr.ndim!=1 or not len(arr) or not np.isfinite(arr).all():
            raise ValueError("invalid completed forecast")
        if clock()>=deadline:
            raise BudgetExpired
        gap = float(arr.min())
        obj = cost(z,target)
        item = (z.copy(),plan,gap,obj)
        if best is None or gap>best[2] or (gap==best[2] and obj<best[3]):
            best = item
        if gap>=THRESHOLD and (feasible is None or obj<feasible[3]):
            feasible = item
        cache[key] = arr
        return arr
    try:
        for seed in seeds:
            assess(seed)
            if feasible is not None and feasible[3]<1e-14:
                break
        if feasible is None or feasible[3]>=1e-14:
            x0 = (feasible if feasible is not None else best)[0]
            result = minimize(lambda z:cost(z,target),x0,method="SLSQP",
                bounds=[(0.,1.)]*len(target),
                constraints=[{"type":"ineq","fun":lambda z:assess(z)-THRESHOLD}],
                options={"maxiter":3,"ftol":1e-6,"eps":.002,"disp":False})
            status = int(result.status)
            assess(result.x)
    except BudgetExpired:
        status = -10
        interrupted = True
    selected = feasible if feasible is not None else best
    if selected is None:
        return retreat,-1.,True,len(cache),status,interrupted,True
    retreat_selected = bool(np.allclose(selected[0],retreat_z,rtol=0.,atol=1e-9))
    return selected[1].copy(),selected[2],feasible is None,len(cache),status,interrupted,retreat_selected


def experiment(fixture="offset",seed=26,frame=None,duration=4.,stats=None):
    # Import solver before the first timed decision to exclude one-time import.
    from scipy.optimize import minimize
    del minimize
    mj,m,groups,obstacle = setup()
    _,plant,pg,po = setup()
    plant.dof_damping[:] *= 1.20
    plant.actuator_ctrlrange[:] *= .90
    geo,plant_geo = Geometry(mj,m,groups,obstacle),Geometry(mj,plant,pg,po)
    scratch = mj.MjData(m)
    states = [home(mj,plant),home(mj,plant)]
    histories,rows,records = [[],[]],[[],[]],[[],[]]
    warm = [None,None]
    held = [HOME_PAIR.copy(),HOME_PAIR.copy()]
    decisions = [(0.,0.,False,0.),(0.,0.,False,0.)]
    dt = float(plant.opt.timestep)
    nsteps = round(duration/dt)
    nq,nv,np_ = noise_stream(seed,nsteps)
    for d in states:
        move_obstacle(d,0.,fixture)
        mj.mj_forward(plant,d)
    for k in range(nsteps):
        for i,d in enumerate(states):
            histories[i].append((d.qpos.copy()+nq[k],d.qvel.copy()+nv[k],d.mocap_pos[0].copy()+np_[k]))
            desired = desired_at(d.time+dt,"offset")
            if k%CONTROL_STEPS==0:
                start = perf_counter()
                est = observation(histories[i],dt,m.jnt_range[:,0],m.jnt_range[:,1])
                template = np.stack([desired,desired_at(d.time+dt+STAGE_STEPS*dt,"offset")])
                deadline = start+BUDGET_S
                plan,score,unresolved,neval,status,interrupt,retreat = solve_budgeted(
                    lambda p:observed_rollout(mj,m,scratch,geo,est,p,d.time,bool(i),deadline),
                    template,warm[i],deadline)
                elapsed = (perf_counter()-start)*1000
                held[i] = plan[0].copy()
                # Re-evaluate all warm starts at the next measurement; no reuse
                # of a stale feasibility label. Retain only completed plans.
                warm[i] = plan.copy() if neval else None
                decisions[i] = (-2. if retreat else 1.,score,unresolved,elapsed)
                records[i].append([d.time,neval,status,float(interrupt),float(retreat),elapsed,
                                   est[4],np.linalg.norm(est[2]-d.mocap_pos[0])])
            move_obstacle(d,d.time+dt,fixture)
            step(mj,plant,d,held[i])
            n,f = cross_contacts(mj,plant,d,pg)
            on,of = obstacle_contacts(mj,plant,d,po)
            inter,obs = plant_geo.gaps(d)
            index,score,unresolved,ms = decisions[i]
            rows[i].append([d.time,n,f,on,of,inter,obs,index,score,float(unresolved),ms,
                            *d.mocap_pos[0],*desired,*held[i],*d.qpos])
        if frame is not None and k%20==19:
            frame(plant,states,[r[-1] for r in rows])
    if stats is not None:
        stats.extend(np.asarray(r) for r in records)
    return np.asarray(rows)


def metrics(rows,stats):
    result = summarize(rows,MODES)
    for i,mode in enumerate(MODES):
        r,w = rows[i],stats[i]
        err = r[:,14:28]-r[:,42:56]
        # An explicit joint-tracking proxy, not surgical task completion.
        close = (np.max(np.abs(err[:,[0,7]]),axis=1)<=.1)&(np.max(np.abs(err[:,[2,9]]),axis=1)<=.005)
        result[mode].update({
            "decision_p99_ms":float(np.percentile(w[:,5],99)),
            "complete_forecasts":int(w[:,1].sum()),
            "interrupted_decisions":int(w[:,3].sum()),
            "retreat_decisions":int(w[:,4].sum()),
            "no_completed_forecast_decisions":int(np.count_nonzero(w[:,1]==0)),
            "insertion_rmse_mm":float(1000*np.sqrt(np.mean(err[:,[2,9]]**2))),
            "within_yaw_and_insertion_tolerance_fraction":float(np.mean(close)),
            "obstacle_estimate_rmse_mm":float(1000*np.sqrt(np.mean(w[:,7]**2)))})
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--no-video",action="store_true")
    args = p.parse_args()
    out,media = Path("results/robust_mpc"),Path("media/robust_mpc")
    out.mkdir(parents=True,exist_ok=True)
    media.mkdir(parents=True,exist_ok=True)
    header = ["time_s","arm_contacts","arm_force_n","obstacle_contacts","obstacle_force_n","arm_gap_m","obstacle_gap_m","candidate_id","forecast_m","unresolved","decision_ms","obstacle_x","obstacle_y","obstacle_z"]+[f"{p}_{n}" for p in ("desired","applied","position") for n in NAMES]
    result = {}
    for fixture,seed in (("offset",26),("crossing",27)):
        stats = []
        run = partial(experiment,fixture=fixture,seed=seed,stats=stats)
        rows = render(media/"v0.26.0_robust_mpc.mp4",run=run,mode_labels=MODES,version="v0.26") if fixture=="offset" and not args.no_video else run()
        result[fixture] = metrics(rows,stats)
        for i,mode in enumerate(MODES):
            np.savetxt(out/f"{fixture}_{mode}.csv",rows[i],delimiter=",",header=",".join(header),comments="")
            np.savetxt(out/f"{fixture}_{mode}_work.csv",stats[i],delimiter=",",header="time_s,completed,solver_status,interrupted,retreat,decision_ms,observation_age_s,obstacle_estimate_error_m",comments="")
    payload = {"scope":"synthetic imperfect-observation reference MPC, heuristic uncertainty reserve, soft deadline",
               "search_budget_ms":1000*BUDGET_S,"horizon_ms":120,"delay_ms":40,
               "damping_factor":1.2,"actuator_limit_factor":.9,"fixtures":result}
    (out/"summary.json").write_text(json.dumps(payload,indent=2)+"\n")
    print(json.dumps(payload))


if __name__=="__main__":
    main()
