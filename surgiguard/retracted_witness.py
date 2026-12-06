"""Offline geometric retract/wait/detour witness, not a runtime policy."""
import argparse
import json
from pathlib import Path
import numpy as np
from surgiguard.goal_detour import fixture,reference_at
from surgiguard.challenge_dual import setup,MultiGeometry
from surgiguard.dual_articulated import home
from surgiguard.swept_dual import interval_bound

DURATION=16.
DT=.02
RETRACT_TIME=1.5
DEPARTURE=6.5
STAGING_INSERTION=.055
MARGIN_MM=10.

def reference(name):
    arm,start,goal,_=fixture(name)
    staging=start.copy();staging[arm+2]=STAGING_INSERTION
    a=start.copy();a[arm]=start[arm]/3.;a[arm+2]=.075
    b=goal.copy();b[arm]=goal[arm]/3.;b[arm+2]=.075
    return np.stack([start,staging,staging,a,b,goal]),np.array([0.,RETRACT_TIME,DEPARTURE,8.9,11.3,13.7])

def witness(sc):
    path,times=reference(sc.name)
    mj,m,groups,obs=setup()
    d=home(mj,m);geo=MultiGeometry(mj,m,groups,obs)
    # Include segment boundaries; within each interval the smoothstep
    # interpolant is monotone along a single straight joint segment.
    grid=np.unique(np.r_[np.linspace(0,DURATION,round(DURATION/DT)+1),times])
    prev=None;pg=None;last=None;worst=np.inf;worst_t=None;sample=np.inf
    for t in grid:
        q=reference_at(path,times,t)
        d.qpos[:]=q;d.mocap_pos[:]=sc.centers(t);mj.mj_forward(m,d)
        g=geo.gaps(d);sample=min(sample,float(g.min()))
        bound=float(g.min())
        if prev is not None:
            speed=sc.depth/sc.halfwidth
            travel=np.array([0.,speed*(t-last),0.])
            bound=min(bound,float((np.array([interval_bound(prev,q,a,b) for a,b in zip(pg,g)])-travel).min()))
        if bound<worst:worst,worst_t=bound,float(t)
        prev,pg,last=q,g,t
    return {"status":"audited_retract_wait_detour","minimum_bound_mm":float(1000*worst),
            "minimum_sample_mm":float(1000*sample),"worst_time_s":worst_t,
            "finishes":bool(times[-1]<=DURATION),"path_duration_s":float(times[-1]),
            "pass":bool(worst*1000>=MARGIN_MM and times[-1]<=DURATION)}

def retrospective(out):
    from surgiguard.goal_validation import scenario as old_goal,N_PAIRS as old_n
    from surgiguard.window_validation import scenario as old_window,N_PAIRS as window_n
    rows=[]
    for label,func,n in (("rc5",old_goal,old_n),("rc6",old_window,window_n)):
        for i in range(n):
            sc=func(i);result=witness(sc)
            rows.append({"study":label,"index":i,"seed":sc.seed,"cohort":sc.cohort,**result})
    payload={"scope":"post hoc independent reference construction; original failed audits retained",
             "completed":len(rows),"passed":sum(r["pass"] for r in rows),
             "minimum_bound_mm":min(r["minimum_bound_mm"] for r in rows),"cases":rows}
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(payload,indent=2)+"\n")
    print(json.dumps({k:v for k,v in payload.items() if k!="cases"}))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True)
    retrospective(p.parse_args().out)
