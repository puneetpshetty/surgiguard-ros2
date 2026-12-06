"""Goal-preserving detour execution under moving obstacles and delayed sensing.

Static path is planned once, then its timing is governed by native short-horizon
forecasts. This is online path-time adjustment and bounded reference recovery,
not a full online spatial planner or a certified safety controller.
"""
import argparse
import json
from functools import partial
from pathlib import Path
from time import perf_counter

import numpy as np

from surgiguard.goal_detour import fixture, make_plan, schedule, reference_at
from surgiguard.challenge_dual import setup, MultiGeometry, forecast, estimate_at
from surgiguard.dual_articulated import home, step, cross_contacts
from surgiguard.dynamic_dual import obstacle_contacts, render
from surgiguard.robust_mpc import BudgetExpired
from surgiguard.deadline_dual import BUDGET_S
from surgiguard.predictive_dual import CONTROL_STEPS
from surgiguard.optimized_dual import THRESHOLD
from surgiguard.uncertain_dual import Q_NOISE,V_NOISE,OBS_NOISE

MODES=("open_loop_detour","governed_detour")
CASES=(("left_tool",301,"moving"),("right_tool",302,"moving"),
       ("left_tool",303,"dropout"),("right_tool",304,"dropout"))
STAGE_STEPS=20
DURATION=14.
MAX_AGE=.12


def centers_at(name,t):
    _,_,_,centers=fixture(name)
    # A continuous temporary incursion into the original retracted corridor.
    # The obstacle eventually returns to its original location.
    pulse=np.clip(1.-abs(t-3.8)/1.6,0.,1.)
    centers[0,2]-=.052*pulse
    return centers


def available(t,fault):
    return not (fault=="dropout" and 3.1<=t<3.35)


def choose_action(options,evaluate,deadline,clock=perf_counter):
    """First fully feasible candidate; otherwise best completed clearance.

    No completed forecast -> explicit unresolved first hold candidate.
    The final option must be a measured local hold; never trust partial results.
    """
    opts=list(options)
    if not opts: raise ValueError("empty options")
    best=None;n=0;interrupted=False
    for code,progress,plan in opts:
        if clock()>=deadline:
            interrupted=True;break
        try: arr=np.asarray(evaluate(plan),float)
        except BudgetExpired:
            interrupted=True;break
        if clock()>=deadline:
            interrupted=True;break
        if arr.ndim!=1 or not len(arr) or not np.isfinite(arr).all():
            raise ValueError("invalid completed forecast")
        score=float(arr.min());n+=1
        candidate=(code,progress,plan.copy(),score)
        if best is None or score>best[3]:best=candidate
        if score>=THRESHOLD:return (*candidate,False,n,interrupted)
    if best is None:
        code,progress,plan=opts[-1]
        best=(code,progress,plan.copy(),-1.)
    return (*best,True,n,interrupted)


def actions(path,times,progress,period,local,arm,lo,hi,stale):
    local=np.clip(local,lo,hi)
    hold=np.tile(local,(2,1))
    opts=[]
    if not stale:
        for scale in (1.,.5):
            p=min(times[-1],progress+scale*period)
            future=min(times[-1],p+scale*.04)
            opts.append((1 if scale==1 else 2,p,np.stack([reference_at(path,times,p),reference_at(path,times,future)])))
        # A bounded insertion correction without advancing the path clock.
    q=local.copy()
    q[arm+2]=max(lo[arm+2],q[arm+2]-.008)
    opts.extend([(3,progress,np.tile(q,(2,1))),(0,progress,hold)])
    return opts


def experiment(name="left_tool",seed=301,fault="moving",frame=None,stats=None,duration=DURATION,scenario=None,departure_gate=False):
    from surgiguard.departure_gate import DepartureGate
    gate=DepartureGate() if departure_gate else None
    path,meta=make_plan(name)
    if path is None:raise RuntimeError("no registered geometric path")
    times=schedule(path)
    arm,start,goal,_=fixture(name)
    mj,m,groups,obs=setup()
    _,plant,pg,po=setup()
    plant.dof_damping[:]*=1.10 if scenario is None else scenario.damping
    plant.actuator_ctrlrange[:]*=.95 if scenario is None else scenario.actuator
    center_fn=(lambda t:centers_at(name,t)) if scenario is None else scenario.centers
    available_fn=(lambda t:available(t,fault)) if scenario is None else scenario.available
    lag=.04 if scenario is None else scenario.lag
    noise=.5 if scenario is None else scenario.noise
    geo=MultiGeometry(mj,m,groups,obs);actual_geo=MultiGeometry(mj,plant,pg,po)
    scratch=mj.MjData(m)
    states=[home(mj,plant),home(mj,plant)]
    dt=float(plant.opt.timestep);period=CONTROL_STEPS*dt
    nsteps=round(duration/dt)
    rng=np.random.default_rng(seed)
    nq=rng.uniform(-1,1,(nsteps,14))*Q_NOISE*noise
    nv=rng.uniform(-1,1,(nsteps,14))*V_NOISE*noise
    np_=rng.uniform(-1,1,(nsteps,2,3))*OBS_NOISE*noise
    for d in states:
        d.qpos[:]=start;d.qvel[:]=0.;d.mocap_pos[:]=center_fn(0.)
        mj.mj_forward(plant,d)
    rows=[[],[]];records=[];history=[];progress=0.
    held=start.copy();score=0.;unresolved=True;code=0;ms=0.
    lo,hi=plant.jnt_range[:,0],plant.jnt_range[:,1]
    for k in range(nsteps):
        d=states[1];t=d.time
        if k==0 or available_fn(t):
            history.append((t,d.qpos.copy()+nq[k],d.qvel.copy()+nv[k],d.mocap_pos.copy()+np_[k]))
        if k%CONTROL_STEPS==0:
            begun=perf_counter();deadline=begun+BUDGET_S
            est=estimate_at(history,t,lo,hi,lag=lag)
            # Local servo state remains available, unlike the delayed obstacle data.
            est=(np.clip(d.qpos,lo,hi),d.qvel.copy(),est[2],est[3],est[4])
            stale=est[4]>MAX_AGE
            blocked=gate is not None and not gate.update(t,est)
            options=actions(path,times,progress,period,d.qpos,arm,lo,hi,stale or blocked)
            if blocked:
                # Preserve the safe staging configuration while waiting; the
                # normal bounded retract/local-hold alternatives remain.
                options.insert(0,(0,progress,np.tile(start,(2,1))))
            code,new_progress,plan,score,unresolved,n,interrupted=choose_action(
                options,lambda p:forecast(mj,m,scratch,geo,est,p,t,deadline,True,stage_steps=STAGE_STEPS),deadline)
            # Never advance virtual time on an unresolved forecast or stale data.
            if not unresolved and not stale and not blocked:progress=new_progress
            if stale:unresolved=True
            held=plan[0].copy();ms=1000*(perf_counter()-begun)
            records.append([t,progress,code,score,float(unresolved),n,float(interrupted),ms,est[4],float(stale)])
        for i,d in enumerate(states):
            t=d.time
            q=reference_at(path,times,t+dt) if i==0 else held
            d.mocap_pos[:]=center_fn(t+dt)
            step(mj,plant,d,q)
            n,f=cross_contacts(mj,plant,d,pg)
            oc=[obstacle_contacts(mj,plant,d,int(o)) for o in po]
            g=actual_geo.gaps(d)
            rows[i].append([d.time,n,f,sum(z[0] for z in oc),max(z[1] for z in oc),
                g[0],min(g[1:]),float(code if i else 1),score if i else 0.,
                float(unresolved if i else False),ms if i else 0.,
                *d.mocap_pos[0],*goal,*q,*d.qpos])
        if frame is not None and k%20==19:frame(plant,states,[r[-1] for r in rows])
    if stats is not None:stats.update({"planning":meta,"duration_s":duration,"path_duration_s":float(times[-1]),"decisions":np.asarray(records),"departure_gate_opened_at_s":None if gate is None else gate.opened_at})
    return np.asarray(rows)


def metrics(rows,stats):
    out={}
    for i,mode in enumerate(MODES):
        r=rows[i];err=r[-1,14:28]-r[-1,42:56]
        yaw=float(np.max(np.abs(err[[0,7]])));insertion=float(1000*np.max(np.abs(err[[2,9]])))
        hit=int(np.count_nonzero((r[:,1]>0)|(r[:,3]>0)))
        gap=float(1000*np.minimum(r[:,5],r[:,6]).min())
        out[mode]={"samples":len(r),"contact_samples":hit,"min_gap_mm":gap,
                   "final_yaw_error_rad":yaw,"final_insertion_error_mm":insertion,
                   "goal_reached":bool(yaw<=.1 and insertion<=5.),
                   "clearance_goal_success":bool(hit==0 and gap>=10. and yaw<=.1 and insertion<=5.)}
    w=stats["decisions"]
    out[MODES[1]].update({"p99_ms":float(np.percentile(w[:,7],99)),
        "deadline_misses":int(np.count_nonzero(w[:,7]>=20.)),
        "unresolved_decisions":int(w[:,4].sum()),"stale_decisions":int(w[:,9].sum()),
        "wait_or_retract_decisions":int(np.count_nonzero(np.isin(w[:,2],[0,3]))),
        "path_progress_fraction":float(w[-1,1]/stats["path_duration_s"])})
    return out


def main():
    p=argparse.ArgumentParser();p.add_argument("--no-video",action="store_true");args=p.parse_args()
    out,media=Path("results/dynamic_goal"),Path("media/dynamic_goal")
    out.mkdir(parents=True,exist_ok=True);media.mkdir(parents=True,exist_ok=True)
    results={}
    for name,seed,fault in CASES:
        stats={};run=partial(experiment,name=name,seed=seed,fault=fault,stats=stats)
        rows=render(media/"v0.30rc4_dynamic_goal.mp4",run=run,mode_labels=MODES,version="v0.30rc4") if seed==301 and not args.no_video else run()
        key=f"{name}_{seed}_{fault}"
        results[key]={"planning":stats["planning"],"execution":metrics(rows,stats)}
        np.savez_compressed(out/f"{key}.npz",direct=rows[0],governed=rows[1],decisions=stats["decisions"])
    payload={"scope":"synthetic moving obstacle path-time governor, local servo sensing intact; not certified dynamic safety","fixtures":results}
    (out/"summary.json").write_text(json.dumps(payload,indent=2)+"\n");print(json.dumps(payload))


if __name__=="__main__":main()
