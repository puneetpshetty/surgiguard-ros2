"""Independent offline swept-clearance evaluator (SI units)."""
import numpy as np

def swept_clearance(p0,p1,c0,c1,radius,accel_bound=0.,dt=1.):
    """Return chord minimum and conservative lower bound for curved obstacle.
    Tip is linear; obstacle acceleration norm bounded by accel_bound.
    No claim about unmodeled motion or physical safety.
    """
    a,b,c,d=[np.asarray(x,dtype=float) for x in (p0,p1,c0,c1)]
    if a.shape not in ((2,),(3,)) or any(x.shape!=a.shape for x in (b,c,d)):
        raise ValueError("inconsistent vector dimensions")
    if not np.all(np.isfinite(np.r_[a,b,c,d,radius,accel_bound,dt])) or min(radius,accel_bound,dt)<0 or dt==0:
        raise ValueError("invalid geometry")
    x=a-c; v=b-d-x
    vv=float(v@v)
    t=float(np.clip(-float(x@v)/vv,0,1)) if vv>0 else 0.
    chord=float(np.linalg.norm(x+t*v)-radius)
    return chord,chord-accel_bound*dt**2/8

def audit(rows,scenario,cfg):
    """Audit existing simulation telemetry, including the initial interval.
    Returns per-interval minimum across obstacles and arm pairs.
    """
    prev=np.asarray(scenario.starts,dtype=float)
    n=len(prev); out=[]
    for k in range(0,len(rows),n):
        frame=sorted(rows[k:k+n],key=lambda r:r['arm'])
        if len(frame)!=n or [r['arm'] for r in frame]!=list(range(n)):
            raise ValueError("incomplete frame")
        t=float(frame[0]['t']); start=t-cfg.dt
        curr=np.array([[r['x'],r['y']] for r in frame])
        bounds=[]
        for i in range(n):
            for o in scenario.obstacles:
                c0,_=o.state(start);c1,_=o.state(t)
                acc=np.linalg.norm(o.amplitude)*(2*np.pi*o.frequency)**2
                bounds.append(swept_clearance(prev[i],curr[i],c0,c1,o.radius+cfg.tip_radius,acc,cfg.dt))
            for j in range(i):
                bounds.append(swept_clearance(prev[i],curr[i],prev[j],curr[j],2*cfg.tip_radius))
        out.append(dict(t=t,chord=min(x[0] for x in bounds),lower=min(x[1] for x in bounds),sampled=min(r['clearance'] for r in frame)))
        prev=curr
    return out

def main():
    import argparse,csv
    from pathlib import Path
    from .sim import run,Config
    from .scenarios import SCENARIOS
    p=argparse.ArgumentParser();p.add_argument('--seeds',type=int,default=16);p.add_argument('--out',type=Path,default=Path('results/swept.csv'));a=p.parse_args()
    if a.seeds<1:raise ValueError("positive seed count required")
    records=[]
    for name,s in SCENARIOS.items():
        for seed in range(a.seeds):
            for mode in ('raw','fixed','adaptive'):
                cfg=Config();v=audit(run(name,mode,seed,cfg),s,cfg)
                records.append(dict(scenario=name,seed=seed,mode=mode,minimum_sampled=min(r['sampled'] for r in v),minimum_chord=min(r['chord'] for r in v),minimum_lower=min(r['lower'] for r in v)))
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
if __name__=='__main__':main()
