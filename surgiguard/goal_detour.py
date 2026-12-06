"""Goal-preserving joint-space detour planning for original synthetic geometry.

Static, known obstacles and a reduced yaw/insertion planning subspace. The
geometric path certificate is not a dynamic safety certificate. Native execution
is measured separately, without claiming real-time planning or clinical safety.
"""
import argparse
import heapq
import json
from functools import partial
from pathlib import Path
from time import perf_counter

import numpy as np

from surgiguard.challenge_dual import setup, MultiGeometry
from surgiguard.dual_articulated import home, step, cross_contacts, NAMES
from surgiguard.dynamic_dual import obstacle_contacts, render
from surgiguard.predictive_dual import HOME_PAIR
from surgiguard.swept_dual import interval_bound

MARGIN=.015
SUBDIVISIONS=16
YAWS=np.linspace(-.6,.6,13)
INSERTIONS=np.linspace(.055,.135,9)
MODES=("direct_reference","goal_detour")
FIXTURES=("left_tool","right_tool")


def fixture(name):
    if name not in FIXTURES:
        raise ValueError("unknown fixture")
    arm=0 if name=="left_tool" else 7
    x=-.09 if arm==0 else .09
    start=HOME_PAIR.copy()
    goal=HOME_PAIR.copy()
    start[arm],goal[arm]=(-.6,.6) if arm==0 else (.6,-.6)
    start[arm+2]=goal[arm+2]=.135
    centers=np.array([[x,0.,.155],[-x,.155,.145]])
    return arm,start,goal,centers


def edge_lower_bound(a,b,evaluate,subdivisions=SUBDIVISIONS):
    if subdivisions<1:
        raise ValueError("invalid subdivisions")
    a,b=np.asarray(a,float),np.asarray(b,float)
    if a.shape!=(14,) or b.shape!=(14,) or not np.isfinite([a,b]).all():
        raise ValueError("invalid joint interpolation")
    prev=a
    g=float(evaluate(a))
    lower=g
    for k in range(1,subdivisions+1):
        q=a+(b-a)*(k/subdivisions)
        ng=float(evaluate(q))
        lower=min(lower,ng,interval_bound(prev,q,g,ng))
        prev,g=q,ng
    return float(lower)


def plan_grid(start,goal,arm,evaluate,margin=MARGIN):
    """A* over yaw/insertion grid; full-link swept checks for each edge."""
    if arm not in (0,7):
        raise ValueError("invalid arm")
    start,goal=np.asarray(start,float),np.asarray(goal,float)
    if start.shape!=(14,) or goal.shape!=(14,) or not np.isfinite([start,goal]).all():
        raise ValueError("invalid endpoints")
    other=np.delete(np.arange(14),[arm,arm+2])
    if not np.allclose(start[other],goal[other],atol=1e-10,rtol=0):
        raise ValueError("goal changes unplanned coordinates")
    def node(q):
        i=int(np.argmin(abs(YAWS-q[arm])))
        j=int(np.argmin(abs(INSERTIONS-q[arm+2])))
        if not np.allclose([YAWS[i],INSERTIONS[j]],q[[arm,arm+2]],atol=1e-10,rtol=0):
            raise ValueError("endpoints must lie on the registered grid")
        return i,j
    def config(n):
        q=start.copy()
        q[arm],q[arm+2]=YAWS[n[0]],INSERTIONS[n[1]]
        return q
    def weight(a,b):
        return abs(YAWS[a[0]]-YAWS[b[0]])/.25+abs(INSERTIONS[a[1]]-INSERTIONS[b[1]])/.04
    begin,end=node(start),node(goal)
    cache={}
    def clearance(q):
        key=np.round(q,12).tobytes()
        if key not in cache:
            cache[key]=float(evaluate(q))
        return cache[key]
    if min(clearance(start),clearance(goal))<margin:
        return None,{"status":"endpoint_below_margin","expanded":0,"geometry_calls":len(cache)}
    queue=[(weight(begin,end),0.,begin)]
    costs={begin:0.}
    parents={}
    expanded=0
    while queue:
        _,cost,current=heapq.heappop(queue)
        if cost>costs[current]+1e-12:
            continue
        expanded+=1
        if current==end:
            path=[end]
            while path[-1]!=begin:
                path.append(parents[path[-1]])
            q=np.stack([config(n) for n in reversed(path)])
            # Greedy shortcutting with the same independent swept audit.
            compact=[q[0]]
            k=0
            while k<len(q)-1:
                j=len(q)-1
                while j>k+1 and edge_lower_bound(q[k],q[j],clearance,max(SUBDIVISIONS, int(np.ceil(100*np.max(abs(q[j]-q[k]))))))<margin:
                    j-=1
                compact.append(q[j]);k=j
            return np.stack(compact),{"status":"path_found","expanded":expanded,"geometry_calls":len(cache)}
        for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
            nxt=current[0]+di,current[1]+dj
            if not(0<=nxt[0]<len(YAWS) and 0<=nxt[1]<len(INSERTIONS)):
                continue
            nc=cost+weight(current,nxt)
            if nc>=costs.get(nxt,np.inf)-1e-12:
                continue
            a,b=config(current),config(nxt)
            if min(clearance(a),clearance(b))<margin or edge_lower_bound(a,b,clearance)<margin:
                continue
            costs[nxt]=nc;parents[nxt]=current
            heapq.heappush(queue,(nc+weight(nxt,end),nc,nxt))
    return None,{"status":"no_grid_path","expanded":expanded,"geometry_calls":len(cache)}


def schedule(path):
    delta=np.abs(np.diff(path,axis=0))
    # Conservative reference rates, with a minimum dwell-equivalent segment time.
    durations=np.maximum(.5,1.5*np.maximum(delta[:,[0,7]].max(axis=1)/.25,delta[:,[2,9]].max(axis=1)/.04))
    return np.r_[0.,np.cumsum(durations)]


def reference_at(path,times,t):
    if t>=times[-1]: return path[-1].copy()
    i=max(0,int(np.searchsorted(times,t,side="right")-1))
    u=np.clip((t-times[i])/(times[i+1]-times[i]),0.,1.)
    u=u*u*(3-2*u)
    return path[i]+u*(path[i+1]-path[i])


def make_plan(name):
    mj,m,groups,obs=setup()
    geo=MultiGeometry(mj,m,groups,obs)
    arm,start,goal,centers=fixture(name)
    d=home(mj,m)
    d.mocap_pos[:]=centers
    def evaluate(q):
        d.qpos[:]=q
        mj.mj_forward(m,d)
        return float(geo.gaps(d).min())
    direct=edge_lower_bound(start,goal,evaluate,128)
    started=perf_counter()
    path,meta=plan_grid(start,goal,arm,evaluate)
    meta.update({"planning_ms":1000*(perf_counter()-started),"direct_bound_mm":1000*direct,
                 "start_gap_mm":1000*evaluate(start),"goal_gap_mm":1000*evaluate(goal)})
    if path is not None:
        meta["planned_bound_mm"]=1000*min(edge_lower_bound(a,b,evaluate,max(128,int(np.ceil(100*np.max(abs(b-a)))))) for a,b in zip(path[:-1],path[1:]))
        meta["waypoints"]=path.tolist()
    return path,meta


def experiment(name="left_tool",frame=None,stats=None):
    path,meta=make_plan(name)
    if path is None:
        raise RuntimeError("registered detour fixture has no grid path: "+name)
    mj,m,groups,obs=setup()
    geo=MultiGeometry(mj,m,groups,obs)
    arm,start,goal,centers=fixture(name)
    paths=[np.stack([start,goal]),path]
    times=schedule(path)
    schedules=[np.array([0.,times[-1]]),times]
    dt=float(m.opt.timestep)
    nsteps=int(np.ceil((times[-1]+1.5)/dt))
    states=[home(mj,m),home(mj,m)]
    rows=[[],[]]
    for d in states:
        d.qpos[:]=start
        d.qvel[:]=0.
        d.mocap_pos[:]=centers
        mj.mj_forward(m,d)
    for k in range(nsteps):
        for i,d in enumerate(states):
            q=reference_at(paths[i],schedules[i],d.time+dt)
            step(mj,m,d,q)
            n,f=cross_contacts(mj,m,d,groups)
            oc=[obstacle_contacts(mj,m,d,int(o)) for o in obs]
            g=geo.gaps(d)
            # Column contract matches native renderer. Desired is goal here;
            # applied is the time-parameterized path reference.
            rows[i].append([d.time,n,f,sum(z[0] for z in oc),max(z[1] for z in oc),
                g[0],min(g[1:]),float(i),meta["direct_bound_mm" if i==0 else "planned_bound_mm"]/1000,
                0.,0.,*centers[0],*goal,*q,*d.qpos])
        if frame is not None and k%20==19:
            frame(m,states,[r[-1] for r in rows])
    if stats is not None: stats.update(meta)
    return np.asarray(rows)


def summarize(rows):
    out={}
    for i,mode in enumerate(MODES):
        r=rows[i]
        err=r[-1,14:28]-r[-1,42:56]
        yaw=float(np.max(np.abs(err[[0,7]])))
        insertion=float(np.max(np.abs(err[[2,9]]))*1000)
        hit=int(np.count_nonzero((r[:,1]>0)|(r[:,3]>0)))
        gap=float(1000*np.minimum(r[:,5],r[:,6]).min())
        out[mode]={"samples":len(r),"contact_samples":hit,"minimum_gap_mm":gap,
                   "final_yaw_error_rad":yaw,"final_insertion_error_mm":insertion,
                   "goal_reached":bool(yaw<=.1 and insertion<=5.),
                   "clearance_goal_success":bool(hit==0 and gap>=10. and yaw<=.1 and insertion<=5.)}
    return out


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--no-video",action="store_true")
    args=p.parse_args()
    out,media=Path("results/goal_detour"),Path("media/goal_detour")
    out.mkdir(parents=True,exist_ok=True);media.mkdir(parents=True,exist_ok=True)
    result={}
    for name in FIXTURES:
        meta={}
        run=partial(experiment,name=name,stats=meta)
        rows=render(media/"v0.30rc3_goal_detour.mp4",run=run,mode_labels=MODES,version="v0.30rc3") if name==FIXTURES[0] and not args.no_video else run()
        result[name]={"planning":meta,"execution":summarize(rows)}
        np.savez_compressed(out/f"{name}.npz",direct=rows[0],detour=rows[1])
    payload={"scope":"static known synthetic obstacles, reduced 2-axis planner; geometric certificates not dynamic guarantees",
             "margin_mm":1000*MARGIN,"fixtures":result}
    (out/"summary.json").write_text(json.dumps(payload,indent=2)+"\n")
    print(json.dumps(payload))


if __name__=="__main__":
    main()
