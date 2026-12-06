"""Bounded synthetic contact-force admittance; no clinical or hardware use."""
import numpy as np

def advance(offset, force, target, dt, *, gain=.015, limit=.004, speed=.008):
    """Positive offset advances toward the surrogate along world +Z."""
    vals=np.array([offset,force,target,dt,gain,limit,speed])
    if not np.isfinite(vals).all() or min(force,target,gain)<0 or min(dt,limit,speed)<=0 or abs(offset)>limit:
        raise ValueError("invalid force controller state")
    return float(np.clip(offset+dt*np.clip(gain*(target-force),-speed,speed),-limit,limit))

def run(mj,m,frame=None):
    from surgiguard.needle_task import solve_tip
    from surgiguard.modular_twin import HOME,KP,KD
    d=mj.MjData(m); d.qpos[:16]=HOME
    d.mocap_pos[:]=[[0,.3,.15],[0,-.3,.15]]
    mj.mj_forward(m,d)
    ref=mj.MjData(m); ref.qpos[:16]=HOME; ref.mocap_pos[:]=d.mocap_pos
    site=mj.mj_name2id(m,mj.mjtObj.mjOBJ_SITE,"needle_tip")
    obstacle=mj.mj_name2id(m,mj.mjtObj.mjOBJ_GEOM,"contact_surrogate")
    start=d.site_xpos[site].copy()
    offset=0.; force=0.; rows=[]
    for k in range(2000):
        target=.08 if k>=250 else 0.
        offset=advance(offset,force,target,m.opt.timestep)
        desired=start+np.array([0.,0.,offset])
        q=solve_tip(mj,m,ref,site,desired)[:16]
        d.ctrl[:]=np.clip(d.qfrc_bias[:16]-d.qfrc_passive[:16]+KP*(q-d.qpos[:16])-KD*d.qvel[:16],m.actuator_ctrlrange[:,0],m.actuator_ctrlrange[:,1])
        mj.mj_step(m,d); mj.mj_forward(m,d)
        force=0.
        for i in range(d.ncon):
            c=d.contact[i]
            if obstacle in (c.geom1,c.geom2):
                wrench=np.zeros(6); mj.mj_contactForce(m,d,i,wrench)
                force+=max(0.,float(wrench[0]))
        rows.append([d.time,target,force,offset,d.qpos[-1]])
        if frame and (k+1)%20==0: frame(d)
    a=np.asarray(rows)
    if not np.isfinite(a).all(): raise RuntimeError("nonfinite force trace")
    return a

def main():
    import json, subprocess
    from pathlib import Path
    from surgiguard.needle_mount import contact_model
    out=Path("results/needle_force_control"); out.mkdir(parents=True,exist_ok=True)
    media=Path("media/needle_force_control"); media.mkdir(parents=True,exist_ok=True)
    mj,m=contact_model(out/"model.xml")
    cam=mj.MjvCamera(); mj.mjv_defaultCamera(cam)
    cam.lookat[:]=[-.09,0,.12]; cam.distance=.30; cam.azimuth=90; cam.elevation=-15
    r=mj.Renderer(m,height=600,width=800)
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","800x600","-r","25","-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p",str(media/"v0.44.0_force_control.mp4")],stdin=subprocess.PIPE)
    try:
        def frame(d):
            r.update_scene(d,camera=cam); p.stdin.write(r.render().tobytes())
        a=run(mj,m,frame)
    finally:
        r.close(); p.stdin.close(); status=p.wait()
    if status: raise RuntimeError("video failed")
    np.savetxt(out/"trace.csv",a,delimiter=",",header="time_s,target_N,force_N,offset_m,mount_m",comments="")
    e=a[250:,2]-a[250:,1]
    summary=dict(rmse_N=float(np.sqrt(np.mean(e**2))),peak_N=float(a[:,2].max()),overshoot_N=float(max(0,e.max())),contact_fraction=float(np.mean(a[250:,2]>0)),saturation_fraction=float(np.mean(np.abs(a[:,3])>=.004-1e-9)),scope="exploratory scalar normal-force feedback, no tracking acceptance claim")
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(summary)

if __name__=="__main__": main()
