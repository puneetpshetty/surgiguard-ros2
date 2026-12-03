"""Independent sampled braking audit; offline synthetic research only."""
import numpy as np
from .brake_calibration import THRESHOLD

def audit(trace, delay, dwell=.1):
    """Audit all axes and require a sustained terminal low-speed interval."""
    x=np.asarray(trace,float)
    if x.ndim!=2 or x.shape[1]!=8 or len(x)<2 or not np.isfinite(x).all():
        raise ValueError("invalid trace")
    if not np.isfinite([delay,dwell]).all() or delay<0 or dwell<=0 or np.any(np.diff(x[:,0])<=0):
        raise ValueError("invalid time")
    t=x[:,0]
    quiet=np.all(np.abs(x[:,4:7])<=THRESHOLD,axis=1)&(t>=delay)
    bad=np.flatnonzero(~quiet)
    start=int(bad[-1]+1) if len(bad) else 0
    duration=float(t[-1]-t[start]) if start<len(t) else 0.
    return {"travel":np.max(np.abs(x[:,1:4]-x[0,1:4]),axis=0).tolist(),
            "terminal_quiet_s":duration,"settled":bool(duration+1e-12>=dwell),
            "settling_start_s":float(t[start]) if start<len(t) else None}

def main():
    import json
    from pathlib import Path
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    root=Path("results/brake_calibration")
    records=json.loads((root/"summary.json").read_text())
    result=[]
    for i,r in enumerate(records):
        x=np.loadtxt(root/f"trial_{i:03}.csv",delimiter=",",skiprows=1)
        a=audit(x,r["delay"])
        cross=[v if j!=r["axis"] else 0. for j,v in enumerate(a["travel"])]
        result.append(dict(trial=i,axis=r["axis"],cross_axis_travel=cross,**a))
    if not result: raise RuntimeError("no trials")
    summary={"trials":len(result),"unsettled":sum(not r["settled"] for r in result),
             "max_cross_axis_travel":np.max([r["cross_axis_travel"] for r in result],axis=0).tolist()}
    (root/"audit.json").write_text(json.dumps(dict(summary=summary,trials=result),indent=2)+"\n")
    print(json.dumps(summary))
    fig,axes=plt.subplots(1,3,figsize=(12,4),layout="constrained")
    for j,ax in enumerate(axes):
        ax.plot([r["cross_axis_travel"][j] for r in result],".")
        ax.set(xlabel="Trial index",ylabel="rad" if j<2 else "m",title=("Yaw","Pitch","Insertion")[j])
    media=Path("media/brake_calibration");media.mkdir(parents=True,exist_ok=True)
    fig.savefig(media/"cross_axis_audit.png");plt.close(fig)

if __name__=="__main__":main()
