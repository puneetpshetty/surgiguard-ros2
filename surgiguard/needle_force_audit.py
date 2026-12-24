"""Physics-rate contact audit; synthetic rigid-grasp experiment only."""
import json
from pathlib import Path
import numpy as np
from surgiguard.needle_mount import contact_model, measure

def metrics(c, dt):
    timestep=np.asarray(dt)
    if timestep.ndim!=0 or timestep.dtype.kind not in 'iuf':
        raise ValueError("invalid contact timestep")
    dt=float(timestep)
    c=np.asarray(c)
    if c.dtype.kind not in 'iuf':
        raise ValueError("invalid contact trace dtype")
    c=c.astype(np.float64)
    if c.ndim!=2 or c.shape[1]!=4 or len(c)<2 or not np.isfinite(c).all() or dt<=0 or not np.isfinite(dt):
        raise ValueError("invalid contact trace")
    steps=np.diff(c[:,0].astype(np.float64))
    if np.any(steps<=0) or not np.allclose(steps,dt,rtol=1e-6,atol=min(1e-10, dt*1e-6)) or np.any(c[:,2]<0):
        raise ValueError("invalid time or force")
    counts=c[:,1]
    if np.any(counts<0) or np.any(counts!=np.floor(counts)) or np.any((counts==0)&(c[:,2]>0)):
        raise ValueError("invalid contact count or inconsistent force")
    with np.errstate(over='ignore', invalid='ignore'):
        integral=float(np.sum(c[:,2]*dt))
        spring=float(80*np.abs(c[:,3]).max())
    duration=float(np.count_nonzero(c[:,1]))*float(dt)
    if not np.isfinite([integral,spring,duration]).all():
        raise ValueError("nonfinite derived contact metrics")
    return dict(samples=len(c), peak_force_N=float(c[:,2].max()),
                normal_force_time_integral_Ns=integral,
                contact_duration_s=duration,
                peak_displacement_m=float(np.abs(c[:,3]).max()),
                peak_spring_load_N=spring)

def main():
    import subprocess
    out=Path("results/needle_force_audit"); out.mkdir(parents=True,exist_ok=True)
    media=Path("media/needle_force_audit"); media.mkdir(parents=True,exist_ok=True)
    mj,m=contact_model(out/"contact.xml")
    cam=mj.MjvCamera(); mj.mjv_defaultCamera(cam)
    cam.lookat[:]=[-.09,0,.12]; cam.distance=.30; cam.azimuth=90; cam.elevation=-15
    r=mj.Renderer(m,height=600,width=800)
    proc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","800x600","-r","25","-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p",str(media/"v0.43.0_force_audit.mp4")],stdin=subprocess.PIPE)
    try:
        def frame(d):
            r.update_scene(d,camera=cam); proc.stdin.write(r.render().tobytes())
        trace,c=measure(mj,m,frame,physics_rate=True)
    finally:
        r.close(); proc.stdin.close(); status=proc.wait()
    if status: raise RuntimeError("video failed")
    summary=metrics(c,m.opt.timestep)
    mj,n=contact_model(out/"negative.xml",offset=(0.,0.,.15))
    _,negative=measure(mj,n,physics_rate=True)
    summary["negative"]=metrics(negative,n.opt.timestep)
    summary["scope"]="summed normal magnitudes, not net wrench; spring load not tissue force; post-step forward solver samples"
    for name,data in (("contact",c),("negative",negative)):
        np.savetxt(out/(name+".csv"),data,delimiter=",",header="time_s,contact_count,normal_force_sum_N,mount_displacement_m",comments="")
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary))
    if summary["peak_force_N"]<=0 or summary["negative"]["peak_force_N"]!=0: raise RuntimeError("contact controls failed")

if __name__=="__main__": main()
