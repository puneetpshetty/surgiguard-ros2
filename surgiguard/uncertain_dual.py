"""Delayed/noisy observation and model-mismatch collision benchmark.

Offline synthetic research. Reserve is heuristic, not a certified robust set.
Both controllers see the same observation process; neither receives future
ground-truth obstacle positions or live generalized coordinates in its forecast.
"""
import argparse
import json
from pathlib import Path
import subprocess
from time import perf_counter

import numpy as np

from surgiguard.dual_articulated import NAMES, home, step, cross_contacts
from surgiguard.dynamic_dual import setup, gaps, move_obstacle, obstacle_contacts
from surgiguard.predictive_dual import (
    candidates, choose_candidate, desired_at, HOME_PAIR, CONTROL_STEPS,
    HORIZON_STEPS, PREDICT_SAMPLE_STEPS, MARGIN,
)
from surgiguard.swept_dual import interval_bound

MODES = ("nominal_observer", "reserve_observer")
DELAY_STEPS = 20
VELOCITY_WINDOW = 20
Q_NOISE = np.array([.002,.002,.0002,.002,.002,.002,.002]*2)
V_NOISE = np.array([.02,.02,.002,.02,.02,.02,.02]*2)
OBS_NOISE = .001


def noise_stream(seed, n):
    rng = np.random.default_rng(seed)
    return (rng.uniform(-1.,1.,(n,14))*Q_NOISE,
            rng.uniform(-1.,1.,(n,14))*V_NOISE,
            rng.uniform(-OBS_NOISE,OBS_NOISE,(n,3)))


def observation(history, dt, lower, upper, lag=DELAY_STEPS):
    """Propagate last available joint measurement; estimate obstacle velocity."""
    if not history or dt<=0 or lag<0:
        raise ValueError("invalid history or lag")
    now = len(history)-1
    idx = max(0,now-lag)
    old = max(0,idx-VELOCITY_WINDOW)
    q,v,p = (np.asarray(a,float) for a in history[idx])
    age = (now-idx)*dt
    if idx>old:
        pv = (p-np.asarray(history[old][2],float))/((idx-old)*dt)
    else:
        pv = np.zeros(3)
    q = np.clip(q+age*v,lower,upper)
    pos = p+age*pv
    if not all(np.isfinite(a).all() for a in (q,v,pos,pv)):
        raise ValueError("nonfinite observation")
    return q,v,pos,pv,age


def reserve(age, horizon):
    """Heuristic inflation for observation age, forecast drift and mismatch."""
    if age<0 or horizon<0 or not np.isfinite([age,horizon]).all():
        raise ValueError("invalid age")
    return .004 + .035*(age+horizon) + .075*(age+horizon)**2


def forecast(mj,m,scratch,groups,obstacle,estimate,q,time,robust,steps=HORIZON_STEPS):
    qhat,vhat,p,pv,age = estimate
    mj.mj_resetData(m,scratch)
    scratch.qpos[:] = qhat
    scratch.qvel[:] = vhat
    scratch.time = time
    scratch.mocap_pos[0] = p
    mj.mj_forward(m,scratch)
    prev = scratch.qpos.copy()
    inter,obs = gaps(mj,m,scratch,groups,obstacle)
    worst = min(inter,obs)-(reserve(age,0) if robust else 0.)
    prev_elapsed = 0.
    for k in range(steps):
        elapsed = (k+1)*m.opt.timestep
        scratch.mocap_pos[0] = p+elapsed*pv
        step(mj,m,scratch,q)
        if (k+1)%PREDICT_SAMPLE_STEPS==0 or k+1==steps:
            ni,no = gaps(mj,m,scratch,groups,obstacle)
            obstacle_travel = np.linalg.norm(pv)*(elapsed-prev_elapsed)
            bound = min(interval_bound(prev,scratch.qpos,inter,ni),
                        interval_bound(prev,scratch.qpos,obs,no)-obstacle_travel)
            worst = min(worst,bound-(reserve(age,elapsed) if robust else 0.))
            prev,inter,obs,prev_elapsed = scratch.qpos.copy(),ni,no,elapsed
    return float(worst)


def experiment(fixture="crossing",seed=21,frame=None,duration=4.):
    mj,m,groups,obstacle = setup()
    _,plant,pg,po = setup()
    # Predictor remains nominal, while both live plants use identical mismatch.
    plant.dof_damping[:] *= 1.20
    plant.actuator_ctrlrange[:] *= .90
    states = [home(mj,plant),home(mj,plant)]
    scratch = mj.MjData(m)
    rows,histories = [[],[]],[[],[]]
    held = [HOME_PAIR.copy(),HOME_PAIR.copy()]
    decisions = [(0.,False,0.,0.,0.),(0.,False,0.,0.,0.)]
    dt = float(plant.opt.timestep)
    nsteps = round(duration/dt)
    nq,nv,np_ = noise_stream(seed,nsteps)
    for d in states:
        move_obstacle(d,0.,fixture)
        mj.mj_forward(plant,d)
    for k in range(nsteps):
        for i,d in enumerate(states):
            histories[i].append((d.qpos.copy()+nq[k],d.qvel.copy()+nv[k],
                                 d.mocap_pos[0].copy()+np_[k]))
            desired = desired_at(d.time+dt,"offset")
            if k%CONTROL_STEPS==0:
                est = observation(histories[i],dt,m.jnt_range[:,0],m.jnt_range[:,1])
                start = perf_counter()
                options = ((scale,q,forecast(mj,m,scratch,groups,obstacle,est,q,d.time,bool(i)))
                           for scale,q in candidates(desired))
                _,q,pred,unresolved = choose_candidate(options,MARGIN)
                held[i] = q
                decisions[i] = (pred,unresolved,1000*(perf_counter()-start),
                                np.linalg.norm(est[2]-d.mocap_pos[0]),est[4])
            move_obstacle(d,d.time+dt,fixture)
            step(mj,plant,d,held[i])
            n,f = cross_contacts(mj,plant,d,pg)
            on,of = obstacle_contacts(mj,plant,d,po)
            inter,obs = gaps(mj,plant,d,pg,po)
            pred,unresolved,ms,error,age = decisions[i]
            rows[i].append([d.time,n,f,on,of,inter,obs,pred,float(unresolved),ms,error,age,
                            *desired,*held[i],*d.qpos])
        if frame is not None and k%20==19:
            frame(plant,states,[r[-1] for r in rows])
    return np.asarray(rows)


def summarize(rows):
    x = np.asarray(rows)
    if x.ndim!=3 or x.shape[0]!=2 or x.shape[2]!=54 or not x.shape[1] or not np.isfinite(x).all():
        raise ValueError("invalid telemetry")
    result = {}
    for mode,r in zip(MODES,x):
        err = r[:,12:26]-r[:,40:54]
        timing = r[::CONTROL_STEPS,9]
        result[mode] = {
            "samples":len(r),"arm_contact_samples":int(np.count_nonzero(r[:,1])),
            "obstacle_contact_samples":int(np.count_nonzero(r[:,3])),
            "peak_obstacle_force_n":float(r[:,4].max()),
            "minimum_arm_gap_mm":float(1000*r[:,5].min()),
            "minimum_obstacle_gap_mm":float(1000*r[:,6].min()),
            "below_margin_samples":int(np.count_nonzero(np.minimum(r[:,5],r[:,6])<MARGIN)),
            "unresolved_samples":int(np.count_nonzero(r[:,8])),
            "yaw_rmse_rad":float(np.sqrt(np.mean(err[:,[0,7]]**2))),
            "obstacle_estimate_rmse_mm":float(1000*np.sqrt(np.mean(r[:,10]**2))),
            "decision_p95_ms":float(np.percentile(timing,95)),
            "deadline_misses":int(np.count_nonzero(timing>20.)),
        }
    return result


def render(path):
    import mujoco as mj
    from PIL import Image,ImageDraw,ImageFont
    w,h = 640,480
    camera = mj.MjvCamera()
    mj.mjv_defaultCamera(camera)
    camera.lookat[:] = [0,0,.04]
    camera.distance,camera.azimuth,camera.elevation = .58,90,-15
    proc = subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo",
                             "-pix_fmt","rgb24","-s",f"{2*w}x{h}","-r","25",
                             "-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p",
                             "-movflags","+faststart",str(path)],stdin=subprocess.PIPE)
    renderer = None
    try:
        def frame(m,states,latest):
            nonlocal renderer
            if renderer is None:
                renderer = mj.Renderer(m,height=h,width=w)
            canvas = Image.new("RGB",(2*w,h))
            for i,d in enumerate(states):
                r = latest[i]
                renderer.update_scene(d,camera=camera)
                panel = Image.fromarray(renderer.render())
                draw = ImageDraw.Draw(panel)
                draw.rectangle((0,0,w,94),fill=(16,24,36))
                font = ImageFont.load_default(size=16)
                labels = [f"v0.21 | {MODES[i]} | t={r[0]:.2f}s",
                          f"obstacle contacts={int(r[3])} | gap={r[6]*1000:.1f} mm",
                          f"forecast={r[7]*1000:.1f} mm | observation age={r[11]*1000:.0f} ms",
                          f"estimate error={r[10]*1000:.1f} mm | unresolved={int(r[8])}"]
                for y,label in enumerate(labels):
                    draw.text((10,7+21*y),label,font=font,fill="white")
                canvas.paste(panel,(i*w,0))
            proc.stdin.write(canvas.tobytes())
        rows = experiment(frame=frame)
    finally:
        if renderer is not None:
            renderer.close()
        proc.stdin.close()
        status = proc.wait()
    if status or not path.exists() or not path.stat().st_size:
        raise RuntimeError("video encoding failed")
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--no-video",action="store_true")
    args = p.parse_args()
    out,media = Path("results/uncertain_dual"),Path("media/uncertain_dual")
    out.mkdir(parents=True,exist_ok=True)
    media.mkdir(parents=True,exist_ok=True)
    header = ["time_s","arm_contacts","arm_force_n","obstacle_contacts","obstacle_force_n",
              "arm_gap_m","obstacle_gap_m","forecast_m","unresolved","decision_ms",
              "obstacle_estimate_error_m","observation_age_s"]+[f"{p}_{n}" for p in ("desired","applied","position") for n in NAMES]
    result = {}
    for fixture,seed in (("crossing",21),("offset",22)):
        rows = render(media/"v0.21.0_uncertain_dual.mp4") if fixture=="crossing" and not args.no_video else experiment(fixture,seed)
        result[fixture] = summarize(rows)
        for mode,r in zip(MODES,rows):
            np.savetxt(out/f"{fixture}_{mode}.csv",r,delimiter=",",header=",".join(header),comments="")
    payload = {"scope":"synthetic imperfect observation, heuristic reserve",
               "delay_ms":40,"damping_factor":1.2,"actuator_limit_factor":.9,"fixtures":result}
    (out/"summary.json").write_text(json.dumps(payload,indent=2)+"\n")
    print(json.dumps(payload))


if __name__=="__main__":
    main()
