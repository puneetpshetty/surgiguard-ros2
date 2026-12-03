"""Native dual articulated gimbal fixture with inter-instrument contacts only."""
import copy
import xml.etree.ElementTree as ET
import numpy as np
from .shaft import capsule_clearance

def build_xml(source, gap=.06):
    if not np.isfinite(gap) or gap<=0: raise ValueError("invalid pivot separation")
    root=ET.fromstring(source)
    world=root.find("worldbody")
    actuator=root.find("actuator")
    body=world.find("body")
    if body is None or actuator is None: raise ValueError("missing robot")
    world.remove(body)
    motors=list(actuator)
    actuator.clear()
    for i in range(2):
        prefix=f"a{i}_"
        arm=copy.deepcopy(body)
        arm.set("pos",f"{(i-.5)*gap} 0 0")
        for node in arm.iter():
            if "name" in node.attrib: node.set("name",prefix+node.get("name"))
            if node.tag=="geom" and (node.get("name")==prefix+"shaft" or node.get("type")=="sphere"):
                if node.get("type")=="sphere": node.set("name",prefix+"tip_geom")
                node.set("contype",str(1<<i))
                node.set("conaffinity",str(1<<(1-i)))
        world.append(arm)
        for motor in motors:
            m=copy.deepcopy(motor);m.set("joint",prefix+m.get("joint"));actuator.append(m)
    return ET.tostring(root,encoding="unicode")

def run(source, mode, gap=.06, *, audit=False):
    import mujoco as mj
    if mode not in ("baseline","staggered","feedback","braking"): raise ValueError(mode)
    model=mj.MjModel.from_xml_string(build_xml(source,gap))
    data=mj.MjData(model)
    data.qpos[:]=[0,0,.105,0,0,.105]
    sites=[mj.mj_name2id(model,mj.mjtObj.mjOBJ_SITE,f"a{i}_tip") for i in range(2)]
    piv=np.array([[-gap/2,0,0],[gap/2,0,0]])
    rows=[]
    dt=model.opt.timestep
    for k in range(round(4/dt)):
        t=k*dt
        phase=lambda s: .5*(1-np.cos(2*np.pi*np.clip(s,0,2)/2))
        requested=np.array([.55*phase(t),0,.105,-.55*phase(t),0,.105])
        target=requested.copy()
        if mode=="staggered": target[3]=-.55*phase(t-2)
        mj.mj_forward(model,data)
        status="nominal"
        lower=0.
        if audit or mode=="braking":
            from .stopping import envelope
            lower=envelope(data.qpos,data.qvel,gap)
        if mode in ("feedback","braking"):
            from .feedback_dual import govern
            target,status=govern(data.qpos,data.qvel,requested,gap)
        if mode=="braking" and lower<.006:
            target=data.qpos.copy()
            status="brake"
        u=data.qfrc_bias-data.qfrc_passive+np.tile([1.5,1.5,65],2)*(target-data.qpos)-np.tile([.15,.15,7],2)*data.qvel
        data.ctrl[:]=np.clip(u,model.actuator_ctrlrange[:,0],model.actuator_ctrlrange[:,1])
        mj.mj_step(model,data);mj.mj_forward(model,data)
        tips=data.site_xpos[sites].copy()
        # Full 200 mm shaft centerlines, including proximal portions.
        directions=(tips-piv)/np.linalg.norm(tips-piv,axis=1)[:,None]
        starts=tips-.2*directions
        gap_m=min(capsule_clearance(starts[0],tips[0],starts[1],tips[1],.002,.002),
                  capsule_clearance(tips[0],tips[0],starts[1],tips[1],.004,.002),
                  capsule_clearance(starts[0],tips[0],tips[1],tips[1],.002,.004),
                  np.linalg.norm(tips[0]-tips[1])-.008)
        force=0.
        for i in range(data.ncon):
            wrench=np.zeros(6);mj.mj_contactForce(model,data,i,wrench);force+=max(0.,wrench[0])
        row=[data.time,gap_m,force,np.linalg.norm(data.qpos[[0,3]]-requested[[0,3]]),*tips.ravel()]
        if audit:
            row.extend([lower if np.isfinite(lower) else -1.,int(not np.isfinite(lower)),{"nominal":0,"pass":1,"asymmetric":2,"symmetric":3,"unresolved":4,"brake":5}[status]])
        rows.append(row)
    result=np.asarray(rows)
    if not np.all(np.isfinite(result)): raise RuntimeError("nonfinite telemetry")
    return result

def main():
    import json
    from pathlib import Path
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation,FFMpegWriter
    source=Path("models/gimbal.xml").read_text()
    out=Path("results/native_dual");out.mkdir(parents=True,exist_ok=True)
    media=Path("media/native_dual");media.mkdir(parents=True,exist_ok=True)
    traces={};summary=[]
    for gap in (.06,.07,.08):
        for mode in ("baseline","staggered"):
            x=run(source,mode,gap)
            np.savetxt(out/f"{gap}_{mode}.csv",x,delimiter=",",header="t,clearance_m,normal_force_N,yaw_error_rad,x0,y0,z0,x1,y1,z1",comments="")
            summary.append(dict(gap_m=gap,mode=mode,samples=len(x),min_clearance_mm=float(x[:,1].min()*1000),peak_force_N=float(x[:,2].max()),contact_steps=int(np.sum(x[:,2]>1e-6)),yaw_rmse_rad=float(np.sqrt(np.mean(x[:,3]**2)))))
            if gap==.07:traces[mode]=x
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n");print(json.dumps(summary))
    fig,ax=plt.subplots(2,1)
    for mode,x in traces.items():
        ax[0].plot(x[:,0],1000*x[:,1],label=mode);ax[1].plot(x[:,0],x[:,2],label=mode)
    ax[0].set_ylabel("Clearance (mm)");ax[1].set_ylabel("Normal force (N)");ax[1].set_xlabel("Time (s)")
    for a in ax:a.legend()
    fig.tight_layout();fig.savefig(media/"comparison.png");plt.close(fig)
    fig=plt.figure(figsize=(10,5));axes=[fig.add_subplot(121+i,projection="3d") for i in range(2)]
    lines=[]
    for a in axes:
        a.set(xlim=(-100,100),ylim=(-60,60),zlim=(-110,140),xlabel="X mm",ylabel="Y mm",zlabel="Z mm")
        lines.append([a.plot([],[],[],lw=3)[0] for _ in range(2)])
    def update(k):
        for a,ls,(mode,x) in zip(axes,lines,traces.items()):
            tips=x[k,4:].reshape(2,3);piv=np.array([[-.035,0,0],[.035,0,0]])
            starts=tips-.2*(tips-piv)/np.linalg.norm(tips-piv,axis=1)[:,None]
            for l,s,t in zip(ls,starts,tips):l.set_data_3d(*(1000*np.array([s,t])).T)
            a.set_title(f"{mode}: {x[k,2]:.2f} N")
    FuncAnimation(fig,update,frames=range(0,len(next(iter(traces.values()))),40),interval=80).save(media/"dual.mp4",writer=FFMpegWriter(fps=12))
    plt.close(fig)
if __name__=="__main__":main()
