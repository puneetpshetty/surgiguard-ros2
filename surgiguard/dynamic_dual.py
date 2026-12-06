"""Moving-obstacle reference governor, offline synthetic research only."""
import argparse
import json
from pathlib import Path
import subprocess
from time import perf_counter

import numpy as np

from surgiguard.dual_articulated import NAMES, home, step, cross_contacts, primitive_half_extent, aabb_pair_gaps
from surgiguard.predictive_dual import candidates, choose_candidate, desired_at, HOME_PAIR, CONTROL_STEPS, HORIZON_STEPS, PREDICT_SAMPLE_STEPS, MARGIN
from surgiguard.swept_dual import interval_bound

MODEL = Path("models/dynamic_dual.xml")
MODES = ("obstacle_blind", "obstacle_aware")
RADIUS = .012
RESERVE = .002


def obstacle_at(t, fixture="crossing"):
    """Known prescribed motion, not a measured real-world obstacle forecast."""
    phase = 2*np.pi*t/4
    envelope = (1-np.cos(phase))/2
    if fixture == "crossing":
        return np.array([-.035, .09*(1-envelope), .145])
    if fixture == "offset":
        return np.array([.035, -.085*(1-envelope), .135+.012*np.sin(phase)])
    raise ValueError("unknown obstacle fixture")


def sphere_aabb_gap(centers, extents, center, radius):
    """Conservative unsigned separation lower bound; negative is inconclusive."""
    centers, extents, center = map(lambda a: np.asarray(a,float),(centers,extents,center))
    if centers.ndim != 2 or centers.shape[1] != 3 or centers.shape != extents.shape or center.shape != (3,) or not len(centers) or not np.isfinite(centers).all() or not np.isfinite(extents).all() or not np.isfinite(center).all() or np.any(extents<0) or not np.isfinite(radius) or radius<=0:
        raise ValueError("invalid geometry")
    delta = np.maximum(np.abs(centers-center)-extents,0.)
    return float(np.min(np.linalg.norm(delta,axis=1)-radius))


def setup():
    import mujoco as mj
    m = mj.MjModel.from_xml_path(str(MODEL))
    if (m.nq,m.nv,m.nu,m.nmocap)!=(14,14,14,1):
        raise ValueError("unexpected model layout")
    ids = [mj.mj_name2id(m,mj.mjtObj.mjOBJ_JOINT,n) for n in NAMES]
    if ids!=list(range(14)) or not np.array_equal(m.actuator_trnid[:,0],ids):
        raise ValueError("invalid actuator mapping")
    groups = tuple([i for i in range(m.ngeom) if (mj.mj_id2name(m,mj.mjtObj.mjOBJ_GEOM,i) or "").startswith(p+"_")] for p in ("a","b"))
    obstacle = mj.mj_name2id(m,mj.mjtObj.mjOBJ_GEOM,"obstacle_sphere")
    if obstacle<0 or sum(map(len,groups))!=m.ngeom-1:
        raise ValueError("invalid geometry partition")
    return mj,m,groups,obstacle


def gaps(mj,m,d,groups,obstacle):
    kinds = {int(mj.mjtGeom.mjGEOM_BOX):"box",int(mj.mjtGeom.mjGEOM_CAPSULE):"capsule",int(mj.mjtGeom.mjGEOM_CYLINDER):"cylinder"}
    ids = np.array(groups[0]+groups[1])
    centers = d.geom_xpos[ids]
    extents = np.asarray([primitive_half_extent(kinds[int(m.geom_type[i])],m.geom_size[i],d.geom_xmat[i]) for i in ids])
    n = len(groups[0])
    inter = float(np.min(aabb_pair_gaps(centers[:n],extents[:n],centers[n:],extents[n:])))
    obs = sphere_aabb_gap(centers,extents,d.geom_xpos[obstacle],float(m.geom_size[obstacle,0]))
    return inter,obs


def obstacle_contacts(mj,m,d,obstacle):
    n,peak = 0,0.
    wrench = np.zeros(6)
    for i in range(d.ncon):
        c = d.contact[i]
        if obstacle in (int(c.geom1),int(c.geom2)):
            n += 1
            if c.efc_address>=0:
                mj.mj_contactForce(m,d,i,wrench)
                peak = max(peak,float(np.linalg.norm(wrench[:3])))
    return n,peak


def move_obstacle(d,t,fixture,aware=True):
    d.mocap_pos[0] = obstacle_at(t,fixture) if aware else [2.,2.,2.]


def forecast(mj,m,live,scratch,groups,obstacle,q,fixture,aware,steps=HORIZON_STEPS):
    mj.mj_resetData(m,scratch)
    scratch.qpos[:] = live.qpos
    scratch.qvel[:] = live.qvel
    scratch.time = live.time
    scratch.ctrl[:] = live.ctrl
    scratch.qacc_warmstart[:] = live.qacc_warmstart
    move_obstacle(scratch,scratch.time,fixture,aware)
    mj.mj_forward(m,scratch)
    prev = scratch.qpos.copy()
    inter,obs = gaps(mj,m,scratch,groups,obstacle)
    worst = min(inter,obs) if aware else inter
    prev_center = scratch.mocap_pos[0].copy()
    for k in range(steps):
        move_obstacle(scratch,scratch.time+m.opt.timestep,fixture,aware)
        step(mj,m,scratch,q)
        if (k+1)%PREDICT_SAMPLE_STEPS==0 or k+1==steps:
            new_inter,new_obs = gaps(mj,m,scratch,groups,obstacle)
            bound = interval_bound(prev,scratch.qpos,inter,new_inter)
            if aware:
                # Extra sphere travel allowance along its straight endpoint
                # interpolant; not a bound on arbitrary obstacle motion.
                travel = float(np.linalg.norm(scratch.mocap_pos[0]-prev_center))
                bound = min(bound,interval_bound(prev,scratch.qpos,obs,new_obs)-travel)
            worst = min(worst,bound,new_inter,new_obs if aware else new_inter)
            prev,inter,obs = scratch.qpos.copy(),new_inter,new_obs
            prev_center = scratch.mocap_pos[0].copy()
    return float(worst)


def experiment(fixture="crossing",frame=None,duration=4.,
               candidate_sets=(candidates,candidates), aware_modes=(False,True)):
    mj,m,groups,obstacle = setup()
    states = [home(mj,m),home(mj,m)]
    scratch = mj.MjData(m)
    rows = [[],[]]
    held = [HOME_PAIR.copy(),HOME_PAIR.copy()]
    decisions = [(1.,0.,False,0.),(1.,0.,False,0.)]
    for d in states:
        move_obstacle(d,0.,fixture)
        mj.mj_forward(m,d)
    for k in range(round(duration/m.opt.timestep)):
        for i,d in enumerate(states):
            desired = desired_at(d.time+m.opt.timestep,"offset")
            if k%CONTROL_STEPS==0:
                start = perf_counter()
                options = ((scale,q,forecast(mj,m,d,scratch,groups,obstacle,q,fixture,aware_modes[i])) for scale,q in candidate_sets[i](desired))
                scale,q,pred,unresolved = choose_candidate(options,MARGIN+RESERVE)
                held[i] = q
                decisions[i] = (scale,pred,unresolved,1000*(perf_counter()-start))
            move_obstacle(d,d.time+m.opt.timestep,fixture)
            step(mj,m,d,held[i])
            n,f = cross_contacts(mj,m,d,groups)
            on,of = obstacle_contacts(mj,m,d,obstacle)
            inter,obs = gaps(mj,m,d,groups,obstacle)
            scale,pred,unresolved,ms = decisions[i]
            rows[i].append([d.time,n,f,on,of,inter,obs,scale,pred,float(unresolved),ms,*d.mocap_pos[0],*desired,*held[i],*d.qpos])
        if frame is not None and k%20==19:
            frame(m,states,[r[-1] for r in rows])
    return np.asarray(rows)


def summarize(rows,modes=MODES):
    x = np.asarray(rows)
    if x.ndim!=3 or x.shape[0]!=2 or x.shape[2]!=56 or not x.shape[1] or not np.isfinite(x).all():
        raise ValueError("invalid paired telemetry")
    result = {}
    for mode,r in zip(modes,x):
        err = r[:,14:28]-r[:,42:56]
        times = r[::CONTROL_STEPS,10]
        result[mode] = {"samples":len(r),"arm_contact_samples":int(np.count_nonzero(r[:,1])),
                        "obstacle_contact_samples":int(np.count_nonzero(r[:,3])),
                        "peak_obstacle_force_n":float(r[:,4].max()),
                        "min_arm_gap_mm":float(1000*r[:,5].min()),
                        "min_obstacle_gap_mm":float(1000*r[:,6].min()),
                        "obstacle_below_margin_samples":int(np.count_nonzero(r[:,6]<MARGIN)),
                        "unresolved_samples":int(np.count_nonzero(r[:,9])),
                        "yaw_rmse_rad":float(np.sqrt(np.mean(err[:,[0,7]]**2))),
                        "decision_p95_ms":float(np.percentile(times,95)),
                        "decision_deadline_misses":int(np.count_nonzero(times>20.))}
    return result


def render(path,run=None,mode_labels=MODES,version='v0.20'):
    import mujoco as mj
    from PIL import Image,ImageDraw,ImageFont
    w,h = 640,480
    camera = mj.MjvCamera()
    mj.mjv_defaultCamera(camera)
    camera.lookat[:] = [0,0,.04]
    camera.distance,camera.azimuth,camera.elevation = .58,90,-15
    proc = subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{2*w}x{h}","-r","25","-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(path)],stdin=subprocess.PIPE)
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
                for y,label in enumerate([f"{version} | {mode_labels[i]} | t={r[0]:.2f}s",f"obstacle contacts={int(r[3])} | force={r[4]:.2f} N",f"arm gap={r[5]*1000:.1f} mm | obstacle gap={r[6]*1000:.1f} mm",f"forecast={r[8]*1000:.1f} mm | unresolved={int(r[9])}"]):
                    draw.text((10,7+21*y),label,font=font,fill="white")
                canvas.paste(panel,(i*w,0))
            proc.stdin.write(canvas.tobytes())
        rows = experiment(frame=frame) if run is None else run(frame=frame)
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
    out,media = Path("results/dynamic_dual"),Path("media/dynamic_dual")
    out.mkdir(parents=True,exist_ok=True)
    media.mkdir(parents=True,exist_ok=True)
    header = ["time_s","arm_contacts","arm_force_n","obstacle_contacts","obstacle_force_n","arm_gap_m","obstacle_gap_m","scale","forecast_m","unresolved","decision_ms","obstacle_x","obstacle_y","obstacle_z"]+[f"{p}_{n}" for p in ("desired","applied","position") for n in NAMES]
    result = {}
    for fixture in ("crossing","offset"):
        rows = render(media/"v0.20.0_dynamic_dual.mp4") if fixture=="crossing" and not args.no_video else experiment(fixture)
        result[fixture] = summarize(rows)
        for mode,r in zip(MODES,rows):
            np.savetxt(out/f"{fixture}_{mode}.csv",r,delimiter=",",header=",".join(header),comments="")
    payload = {"scope":"synthetic prescribed obstacle motion; sampled prediction","radius_mm":RADIUS*1000,"fixtures":result}
    (out/"summary.json").write_text(json.dumps(payload,indent=2)+"\n")
    print(json.dumps(payload))


if __name__=="__main__":
    main()
