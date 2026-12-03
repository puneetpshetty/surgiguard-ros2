"""Offline native braking characterization; no hardware interfaces."""
import itertools
import json
from pathlib import Path
import numpy as np

DECEL=np.array([4.,4.,.2])
DAMP=np.array([.15,.15,7.])
THRESHOLD=np.array([.005,.005,.0002])

def predicted_travel(v,delay,a):
    if not np.isfinite([v,delay,a]).all() or delay<0 or a<=0:
        raise ValueError("invalid braking parameters")
    return abs(v)*delay+v*v/(2*a)

def trial(source,axis,speed,delay,pose):
    import mujoco as mj
    if axis not in range(3) or not np.isfinite([speed,delay]).all() or speed==0 or delay<0:
        raise ValueError("invalid trial")
    model=mj.MjModel.from_xml_string(source)
    data=mj.MjData(model)
    data.qpos[:]=pose
    data.qvel[axis]=speed
    dt=model.opt.timestep
    if abs(round(delay/dt)*dt-delay)>1e-10: raise ValueError("delay must align with timestep")
    rows=[[0.,*data.qpos,*data.qvel,0]]
    for k in range(round((delay+.8)/dt)):
        mj.mj_forward(model,data)
        # During reaction, cancel bias/passive forces; after reaction use
        # the same velocity damping as native_dual's current-reference hold.
        u=data.qfrc_bias-data.qfrc_passive
        if k>=round(delay/dt): u=u-DAMP*data.qvel
        clipped=np.clip(u,model.actuator_ctrlrange[:,0],model.actuator_ctrlrange[:,1])
        mj.mj_step(model,data)
        rows.append([data.time,*data.qpos,*data.qvel,int(np.any(abs(u-clipped)>1e-12))])
    x=np.asarray(rows)
    if not np.isfinite(x).all(): raise RuntimeError("nonfinite trajectory")
    travel=float(np.max(abs(x[:,axis+1]-x[0,axis+1])))
    bound=predicted_travel(speed,delay,DECEL[axis])
    moving=np.flatnonzero(abs(x[:,axis+4])>THRESHOLD[axis])
    stopped=bool(len(moving)==0 or moving[-1]<len(x)-1)
    return x,dict(axis=axis,speed=speed,delay=delay,pose=list(pose),predicted=bound,realized=travel,exceeds=bool(travel>bound+1e-9),settled=stopped,saturated_steps=int(x[:,7].sum()))

def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation,FFMpegWriter
    from .rcm import direction,tip
    source=Path("models/gimbal.xml").read_text()
    out=Path("results/brake_calibration");out.mkdir(parents=True,exist_ok=True)
    media=Path("media/brake_calibration");media.mkdir(parents=True,exist_ok=True)
    summary=[];traces=[]
    for axis,sign,level,delay,pose in itertools.product(range(3),(-1,1),(.5,1.),(0.,.02,.04),((0.,0.,.105),(.25,-.2,.105))):
        speed=sign*level*(.6 if axis<2 else .02)
        x,r=trial(source,axis,speed,delay,pose)
        np.savetxt(out/f"trial_{len(summary):03}.csv",x,delimiter=",",header="t,yaw,pitch,insertion,vyaw,vpitch,vinsertion,saturated",comments="")
        summary.append(r);traces.append(x)
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps({"trials":len(summary),"exceeds":sum(r["exceeds"] for r in summary),"unsettled":sum(not r["settled"] for r in summary),"max_ratio":max(r["realized"]/r["predicted"] for r in summary)}))
    fig,axes=plt.subplots(1,3,figsize=(12,4),layout="constrained")
    for axis,ax in enumerate(axes):
        g=[r for r in summary if r["axis"]==axis]
        p=np.array([r["predicted"] for r in g]);a=np.array([r["realized"] for r in g])
        ax.scatter(p,a);m=max(p.max(),a.max());ax.plot([0,m],[0,m],"--")
        ax.set(title=("Yaw","Pitch","Insertion")[axis],xlabel="Predicted (rad or m)",ylabel="Realized (rad or m)")
    fig.savefig(media/"calibration.png");plt.close(fig)
    idx=max(range(len(summary)),key=lambda i:summary[i]["realized"]/summary[i]["predicted"])
    x=traces[idx];fig=plt.figure();ax=fig.add_subplot(projection="3d")
    ax.set(xlim=(-100,100),ylim=(-100,100),zlim=(-150,150),xlabel="X mm",ylabel="Y mm",zlabel="Z mm")
    line,=ax.plot([],[],[],lw=4);ax.scatter([0],[0],[0])
    def update(k):
        q=x[k,1:4];end=tip(q);start=end-.2*direction(q)
        line.set_data_3d(*(1000*np.array([start,end])).T);ax.set_title(f"Native braking | {x[k,0]:.3f} s")
    FuncAnimation(fig,update,frames=range(0,len(x),5),interval=40).save(media/"worst_ratio.mp4",writer=FFMpegWriter(fps=25))
    plt.close(fig)
if __name__=="__main__":main()
