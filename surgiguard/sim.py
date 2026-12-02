"""Deterministic paired simulation with synthetic sensing and fault injection."""
from dataclasses import dataclass
import numpy as np
from .control import barrier, project_velocity
from .scenarios import SCENARIOS
from .planner import route

MODES=('raw','fixed','adaptive')
@dataclass(frozen=True)
class Config:
    dt: float=.025
    seconds: float=6.0
    vmax: float=.035
    tip_radius: float=.002
    fixed_margin: float=.002
    sigma: float=.0014
    max_age: float=.10
    alpha: float=9.
    fault_start: float=1.6
    fault_end: float=2.05


def run(name, mode, seed=0, cfg=Config(), *, planning=False):
    if planning and mode!='adaptive': raise ValueError('planning requires adaptive mode')
    if mode not in MODES: raise ValueError(mode)
    s=SCENARIOS[name]; rng=np.random.default_rng(seed)
    p=np.array(s.starts,dtype=float); goals=np.array(s.goals,dtype=float); n=len(p)
    phase=rng.uniform(0,2*np.pi,(n,2)); bias=rng.normal(0,.002,(len(s.obstacles),2))
    steps=int(round(cfg.seconds/cfg.dt)); noise=rng.normal(0,cfg.sigma,(steps,len(s.obstacles),2))
    paths=[None]*n; indices=[1]*n
    rows=[]; last_centers=None; last_time=0.; filt=np.zeros_like(p); prev=np.zeros_like(p)
    for k in range(steps):
        t=k*cfg.dt
        states=[o.state(t) for o in s.obstacles]; centers=np.array([v[0] for v in states]).reshape(-1,2)
        vel=np.array([v[1] for v in states]).reshape(-1,2)
        dropout=cfg.fault_start<=t<cfg.fault_end
        if not dropout or last_centers is None:
            # Deliberately imperfect registration, noise and gradually increasing drift.
            last_centers=centers+bias+noise[k]+np.array([.00065*t,0.]); last_time=t
        age=t-last_time
        targets=goals.copy()
        if planning and len(s.obstacles) and n==1:
            if k%8==0 and age<=cfg.max_age:
                margin=cfg.fixed_margin+3*cfg.sigma+.00065*t+age*.025
                # Conservative short-horizon motion envelope using known model velocity.
                radii=[o.radius+cfg.tip_radius+margin+.2*np.linalg.norm(v) for o,v in zip(s.obstacles,vel)]
                paths[0]=route(p[0],goals[0],last_centers,radii)
                indices[0]=1
            path=paths[0]
            if path is None: targets[0]=p[0]
            else:
                while indices[0]<len(path)-1 and np.linalg.norm(p[0]-path[indices[0]])<.004:
                    indices[0]+=1
                targets[0]=path[indices[0]]
        desired=np.clip(2.3*(targets-p),-cfg.vmax,cfg.vmax)
        desired+=.006*np.sin(2*np.pi*8*t+phase)
        desired=np.clip(desired,-cfg.vmax,cfg.vmax)
        filt=.52*filt+.48*desired
        cmds=[]; intervention=[]; infeasible=[]
        for i in range(n):
            d=desired[i] if mode!='adaptive' else filt[i]
            a=[]; b=[]
            if mode!='raw':
                margin=cfg.fixed_margin if mode=='fixed' else cfg.fixed_margin+3*cfg.sigma+.00065*t+age*.025
                for j,o in enumerate(s.obstacles):
                    # Obstacle velocity is idealized known model velocity in adaptive mode.
                    an,bn=barrier(p[i],last_centers[j],o.radius+cfg.tip_radius,margin,vel[j] if mode=='adaptive' else np.zeros(2),cfg.alpha)
                    a.append(an);b.append(bn)
                for j in range(n):
                    if i==j:continue
                    # Symmetric reciprocal constraint; assumes simultaneous execution.
                    an,bn=barrier(p[i],p[j],2*cfg.tip_radius,margin,np.zeros(2),cfg.alpha/2)
                    a.append(an);b.append(bn)
                if mode=='adaptive' and age>cfg.max_age:
                    u=np.zeros(2); ok=True
                else: u,ok=project_velocity(d,a,b,cfg.vmax)
            else:u,ok=d,True
            cmds.append(u); intervention.append(float(np.linalg.norm(u-desired[i])>.001)); infeasible.append(not ok)
        cmds=np.array(cmds); p=p+cfg.dt*cmds
        # Evaluate against ground truth at the NEW timestamp, not sensed geometry.
        true_next=np.array([o.state(t+cfg.dt)[0] for o in s.obstacles]).reshape(-1,2)
        for i in range(n):
            clear=[np.linalg.norm(p[i]-c)-o.radius-cfg.tip_radius for c,o in zip(true_next,s.obstacles)]
            clear += [np.linalg.norm(p[i]-p[j])-2*cfg.tip_radius for j in range(n) if i!=j]
            clearance=min(clear) if clear else float('inf')
            rows.append(dict(scenario=name,mode=mode,seed=seed,step=k,t=t+cfg.dt,arm=i,x=p[i,0],y=p[i,1],vx=cmds[i,0],vy=cmds[i,1],desired_vx=desired[i,0],desired_vy=desired[i,1],clearance=clearance,penetration=max(0.,-clearance),intervened=intervention[i],infeasible=int(infeasible[i]),age=age,dropout=int(dropout),goal_error=np.linalg.norm(goals[i]-p[i]),accel=np.linalg.norm(cmds[i]-prev[i])/cfg.dt))
        prev=cmds
    return rows


def metrics(rows, cfg=Config()):
    final=[r for r in rows if r['step']==rows[-1]['step']]
    return dict(scenario=rows[0]['scenario'],mode=rows[0]['mode'],seed=rows[0]['seed'],
      violation_fraction=float(np.mean([r['clearance']<0 for r in rows])),
      any_violation=int(any(r['clearance']<0 for r in rows)),
      min_clearance_mm=1000*min(r['clearance'] for r in rows),
      max_penetration_mm=1000*max(r['penetration'] for r in rows),
      goal_error_mm=1000*max(r['goal_error'] for r in final),
      completed=int(all(r['goal_error']<=.006 for r in final)),
      intervention_fraction=float(np.mean([r['intervened'] for r in rows])),
      infeasible_steps=sum(r['infeasible'] for r in rows),
      mean_accel=float(np.mean([r['accel'] for r in rows])),
      path_length_mm=1000*cfg.dt*sum(np.hypot(r['vx'],r['vy']) for r in rows)/len(final))
