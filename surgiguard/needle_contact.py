"""Selective native needle contact against a fixed synthetic compliant obstacle.
Rigid virtual grasp remains; this is not a tissue or puncture model.
"""
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from surgiguard.needle_task import build, run
from surgiguard.modular_twin import setup, HOME

def contact_model(path, offset=(0.,0.,.006)):
    build(path)
    mj,m=setup(path)
    d=mj.MjData(m); d.qpos[:]=HOME
    d.mocap_pos[:]=[[0,.3,.15],[0,-.3,.15]]
    mj.mj_forward(m,d)
    tip=d.site_xpos[mj.mj_name2id(m,mj.mjtObj.mjOBJ_SITE,"needle_tip")].copy()
    root=ET.parse(path).getroot()
    for g in root.findall(".//body[@name='virtual_needle']/geom"):
        g.set("contype","4"); g.set("conaffinity","4")
    ET.SubElement(root.find("worldbody"),"geom",name="contact_surrogate",
                  type="sphere",size=".003",pos=" ".join(map(str,tip+offset)),
                  contype="4",conaffinity="4",solref=".02 1",rgba=".9 .3 .2 .7")
    ET.ElementTree(root).write(path,encoding="unicode")
    return setup(path)

def measure(mj,m,frame=None):
    obstacle=mj.mj_name2id(m,mj.mjtObj.mjOBJ_GEOM,"contact_surrogate")
    samples=[]
    def observe(d):
        force=0.; count=0
        for i in range(d.ncon):
            c=d.contact[i]
            if obstacle not in (c.geom1,c.geom2): continue
            wrench=np.zeros(6); mj.mj_contactForce(m,d,i,wrench)
            force+=max(0.,float(wrench[0])); count+=1
        samples.append([d.time,count,force])
        if frame: frame(d)
    trace=run(mj,m,frame=observe,cartesian=True)
    contacts=np.asarray(samples)
    if not np.isfinite(contacts).all(): raise RuntimeError("nonfinite contact telemetry")
    return trace,contacts

def main():
    import subprocess
    out=Path("results/needle_contact"); out.mkdir(parents=True,exist_ok=True)
    media=Path("media/needle_contact"); media.mkdir(parents=True,exist_ok=True)
    mj,m=contact_model(out/"contact.xml")
    cam=mj.MjvCamera(); mj.mjv_defaultCamera(cam)
    cam.lookat[:]=[-.09,0,.12]; cam.distance=.30; cam.azimuth=90; cam.elevation=-15
    r=mj.Renderer(m,height=600,width=800)
    proc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","800x600","-r","25","-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p",str(media/"v0.41.0_needle_contact.mp4")],stdin=subprocess.PIPE)
    try:
        def frame(d):
            r.update_scene(d,camera=cam); proc.stdin.write(r.render().tobytes())
        trace,c=measure(mj,m,frame)
    finally:
        r.close(); proc.stdin.close(); status=proc.wait()
    if status: raise RuntimeError("video failed")
    np.savetxt(out/"contact.csv",c,delimiter=",",header="time_s,contact_count,normal_force_sum_N",comments="")
    np.savetxt(out/"trace.csv",trace,delimiter=",")
    summary={"sampled_frames":len(c),"contact_frames":int(np.count_nonzero(c[:,1])),"peak_sampled_normal_force_N":float(c[:,2].max()),"tip_rmse_m":float(np.sqrt(np.mean(np.sum((trace[:,1:4]-trace[:,4:7])**2,axis=1)))),"scope":"rigid grasp; fixed compliant sphere; 25 Hz contact sampling; no puncture or tissue mechanics"}
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n"); print(json.dumps(summary))
    if not np.any(c[:,2]>0): raise RuntimeError("positive contact control failed")

if __name__=="__main__": main()
