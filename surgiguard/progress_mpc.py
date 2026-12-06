"""Budgeted continuous progress search with fresh native feasibility checks."""
import argparse
import json
from functools import partial
from pathlib import Path
from time import perf_counter

import numpy as np

from surgiguard.continuous_mpc import encode, decode, cost, STAGES
from surgiguard.robust_mpc import observed_rollout, solve_budgeted, BudgetExpired, STAGE_STEPS, MAX_EVAL
from surgiguard.deadline_dual import retreat_reference, BUDGET_S
from surgiguard.dynamic_dual import setup, move_obstacle, obstacle_contacts, render, summarize
from surgiguard.dual_articulated import NAMES, home, step, cross_contacts
from surgiguard.optimized_dual import Geometry, THRESHOLD
from surgiguard.predictive_dual import CONTROL_STEPS, HOME_PAIR, desired_at
from surgiguard.swept_dual import interval_bound
from surgiguard.uncertain_dual import observation, noise_stream, reserve

MODES = ("reserve_budgeted_mpc", "progress_search")


def solve_progress(evaluate,template,warm,deadline,clock=perf_counter,max_eval=MAX_EVAL):
    """Anytime continuous line search with fresh feasibility checks.

    Recheck the warm plan first if available; use remaining evaluations for
    progress toward the desired plan or recovery. No finite-difference solver
    overhead. No global optimum or invariant-set guarantee.
    """
    if max_eval<1:
        raise ValueError("invalid evaluation cap")
    target = encode(template)
    retreat = np.tile(retreat_reference(),(STAGES,1))
    rz = encode(retreat)
    wz = encode(warm) if warm is not None else None
    seen = set()
    best = feasible = None
    n = 0
    interrupted = False

    def assess(z):
        nonlocal best,feasible,n
        z = np.clip(np.asarray(z,float),0.,1.)
        key = z.tobytes()
        if key in seen:
            return
        if n>=max_eval or clock()>=deadline:
            raise BudgetExpired
        plan = decode(z,template)
        arr = np.asarray(evaluate(plan),float)
        if arr.ndim!=1 or not len(arr) or not np.isfinite(arr).all():
            raise ValueError("invalid completed forecast")
        if clock()>=deadline:
            raise BudgetExpired
        seen.add(key)
        n += 1
        gap = float(arr.min())
        obj = cost(z,target)
        item = (z.copy(),plan,gap,obj)
        if best is None or gap>best[2] or (gap==best[2] and obj<best[3]):
            best = item
        if gap>=THRESHOLD and (feasible is None or obj<feasible[3]):
            feasible = item

    try:
        if wz is not None:
            assess(wz)
        assess(target)
        if feasible is None:
            # Gradual retraction while keeping target yaw, then yaw reduction.
            mid = target.reshape(STAGES,4).copy()
            mid[:,[1,3]] = .5*(mid[:,[1,3]]+rz.reshape(STAGES,4)[:,[1,3]])
            assess(mid.ravel())
        if feasible is None:
            assess((target+rz)/2)
        if feasible is None:
            assess(rz)
        # Refine toward requested motion, preserving completed feasible
        # incumbents. If none feasible, explore between best clearance and retreat.
        for alpha in (.5,.25,.75,.125):
            anchor = feasible if feasible is not None else best
            if anchor is None or (feasible is not None and feasible[3]<1e-14):
                break
            goal = target if feasible is not None else rz
            assess((1-alpha)*anchor[0]+alpha*goal)
    except BudgetExpired:
        interrupted = True
    selected = feasible if feasible is not None else best
    if selected is None:
        return retreat,-1.,True,n,-10,True,True
    is_retreat = bool(np.allclose(selected[0],rz,rtol=0.,atol=1e-9))
    return selected[1].copy(),selected[2],feasible is None,n,-10 if interrupted else 0,interrupted,is_retreat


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
                method = solve_progress if i else solve_budgeted
                plan,score,unresolved,neval,status,interrupt,retreat = method(
                    lambda p:observed_rollout(mj,m,scratch,geo,est,p,d.time,True,deadline),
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
    out,media = Path("results/progress_mpc"),Path("media/progress_mpc")
    out.mkdir(parents=True,exist_ok=True)
    media.mkdir(parents=True,exist_ok=True)
    header = ["time_s","arm_contacts","arm_force_n","obstacle_contacts","obstacle_force_n","arm_gap_m","obstacle_gap_m","candidate_id","forecast_m","unresolved","decision_ms","obstacle_x","obstacle_y","obstacle_z"]+[f"{p}_{n}" for p in ("desired","applied","position") for n in NAMES]
    result = {}
    for fixture,seed in (("offset",26),("crossing",27)):
        stats = []
        run = partial(experiment,fixture=fixture,seed=seed,stats=stats)
        rows = render(media/"v0.27.0_progress_mpc.mp4",run=run,mode_labels=MODES,version="v0.27") if fixture=="offset" and not args.no_video else run()
        result[fixture] = metrics(rows,stats)
        for i,mode in enumerate(MODES):
            np.savetxt(out/f"{fixture}_{mode}.csv",rows[i],delimiter=",",header=",".join(header),comments="")
            np.savetxt(out/f"{fixture}_{mode}_work.csv",stats[i],delimiter=",",header="time_s,completed,solver_status,interrupted,retreat,decision_ms,observation_age_s,obstacle_estimate_error_m",comments="")
    payload = {"scope":"synthetic matched reserve; continuous progress line search versus budgeted SLSQP",
               "search_budget_ms":1000*BUDGET_S,"horizon_ms":120,"delay_ms":40,
               "damping_factor":1.2,"actuator_limit_factor":.9,"fixtures":result}
    (out/"summary.json").write_text(json.dumps(payload,indent=2)+"\n")
    print(json.dumps(payload))


if __name__=="__main__":
    main()
