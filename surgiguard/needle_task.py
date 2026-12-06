"""Synthetic curved needle path tracking with rigid virtual grasp.
No tissue mechanics, physical grasp or clinical interpretation.
"""
import argparse
import json
import subprocess
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from surgiguard.modular_twin import setup, HOME, KP, KD
from surgiguard.model_library import create_model

def arc(theta, radius=.012):
    return radius*np.array([np.sin(theta),0.,1-np.cos(theta)])

def build(path):
    create_model(path,"needle_driver","grasper")
    root=ET.parse(path).getroot()
    wrist=root.find(".//body[@name='a_wrist_yaw_frame']")
    needle=ET.SubElement(wrist,"body",name="virtual_needle",pos="0 0 .027")
    points=[arc(t) for t in np.linspace(0,np.pi,17)]
    for i,(a,b) in enumerate(zip(points[:-1],points[1:])):
        ET.SubElement(needle,"geom",name=f"needle_{i}",type="capsule",size=".0006",mass=".0001",rgba=".9 .9 .9 1",fromto=" ".join(map(str,np.r_[a,b])),contype="0",conaffinity="0")
    ET.SubElement(needle,"site",name="needle_tip",pos=" ".join(map(str,points[-1])),size=".001")
    ET.ElementTree(root).write(path,encoding="unicode")

def run(mj,m,frame=None):
    d=mj.MjData(m);d.qpos[:]=HOME
    d.mocap_pos[:]=[[0,.3,.15],[0,-.3,.15]]
    mj.mj_forward(m,d)
    s=mj.mj_name2id(m,mj.mjtObj.mjOBJ_SITE,"needle_tip")
    start=d.site_xpos[s].copy()
    ref=mj.MjData(m);ref.qpos[:]=HOME;ref.mocap_pos[:]=d.mocap_pos
    rows=[]
    for k in range(2000):
        t=(k+1)*m.opt.timestep
        phase=2*np.pi*t/4
        target=HOME.copy()
        target[0]=.08*np.sin(phase)
        target[2]+=.006*(1-np.cos(phase))
        target[4]=.25*np.sin(phase)
        target[3]=.35*np.sin(phase)
        ref.qpos[:]=target;mj.mj_forward(m,ref)
        desired=ref.site_xpos[s].copy()
        d.ctrl[:]=np.clip(d.qfrc_bias-d.qfrc_passive+KP*(target-d.qpos)-KD*d.qvel,m.actuator_ctrlrange[:,0],m.actuator_ctrlrange[:,1])
        mj.mj_step(m,d);mj.mj_forward(m,d)
        rows.append(np.r_[t,desired,d.site_xpos[s],d.ncon])
        if frame and k%20==19:frame(d)
    x=np.asarray(rows)
    if not np.isfinite(x).all():raise RuntimeError("nonfinite telemetry")
    return x

def main():
    p=argparse.ArgumentParser();p.add_argument("--no-video",action="store_true");a=p.parse_args()
    out=Path("results/needle_task");out.mkdir(parents=True,exist_ok=True)
    model=out/"virtual_needle.xml";build(model);mj,m=setup(model)
    if a.no_video:x=run(mj,m)
    else:
        media=Path("media/needle_task");media.mkdir(parents=True,exist_ok=True)
        cam=mj.MjvCamera();mj.mjv_defaultCamera(cam);cam.lookat[:]=[-.09,0,.12];cam.distance=.30;cam.azimuth=90;cam.elevation=-15
        r=mj.Renderer(m,height=600,width=800)
        proc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","800x600","-r","25","-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p",str(media/"v0.39.0_needle.mp4")],stdin=subprocess.PIPE)
        try:
            def frame(d):
                r.update_scene(d,camera=cam);proc.stdin.write(r.render().tobytes())
            x=run(mj,m,frame)
        finally:r.close();proc.stdin.close();status=proc.wait()
        if status:raise RuntimeError("video failed")
    err=np.linalg.norm(x[:,1:4]-x[:,4:7],axis=1)
    summary={"samples":len(x),"tip_rmse_m":float(np.sqrt(np.mean(err**2))),"tip_max_error_m":float(err.max()),"contact_samples":int(np.count_nonzero(x[:,-1])),"scope":"rigid virtual grasp; needle collision disabled; joint-space reference tracking only"}
    np.savetxt(out/"trace.csv",x,delimiter=",",header="time_s,target_x,target_y,target_z,actual_x,actual_y,actual_z,contacts",comments="")
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n");print(json.dumps(summary))
if __name__=="__main__":main()
