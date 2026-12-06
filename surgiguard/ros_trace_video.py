"""Render recorded ROS JointState telemetry, not a new physics execution."""
import argparse
import subprocess
from pathlib import Path
import numpy as np
from surgiguard.modular_twin import setup
from PIL import Image,ImageDraw,ImageFont

def main():
    p=argparse.ArgumentParser();p.add_argument("--trace",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--model",type=Path,required=True);p.add_argument("--label",default="SurgiGuard v0.32 | recorded ROS 2 JointState replay")
    a=p.parse_args();rows=np.loadtxt(a.trace,delimiter=",",skiprows=1,ndmin=2)
    if rows.shape[1]!=17 or len(rows)<2 or not np.isfinite(rows).all() or np.any(np.diff(rows[:,0])<=0):raise ValueError("invalid ROS trace")
    mj,m=setup(a.model);d=mj.MjData(m);d.mocap_pos[:]=[[0.,.3,.15],[0.,-.3,.15]]
    cam=mj.MjvCamera();mj.mjv_defaultCamera(cam);cam.lookat[:]=[0,0,.04];cam.distance=.52;cam.azimuth=90;cam.elevation=-18
    a.out.parent.mkdir(parents=True,exist_ok=True)
    renderer=mj.Renderer(m,height=600,width=800)
    proc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","800x600","-r","25","-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(a.out)],stdin=subprocess.PIPE)
    try:
        for t in np.arange(rows[0,0],rows[-1,0],.04):
            d.qpos[:]=[np.interp(t,rows[:,0],rows[:,i]) for i in range(1,17)]
            mj.mj_forward(m,d);renderer.update_scene(d,camera=cam)
            im=Image.fromarray(renderer.render());draw=ImageDraw.Draw(im)
            draw.rectangle((0,0,800,65),fill=(17,24,39));font=ImageFont.load_default(size=18)
            draw.text((12,8),a.label,font=font,fill="white")
            draw.text((12,34),f"Sim clock {t:.2f} s | axial roll {d.qpos[3]:+.3f}, {d.qpos[11]:+.3f} rad",font=font,fill="white")
            proc.stdin.write(im.tobytes())
    finally:
        renderer.close();proc.stdin.close();status=proc.wait()
    if status or not a.out.exists() or not a.out.stat().st_size:raise RuntimeError("replay failed")
if __name__=="__main__":main()
