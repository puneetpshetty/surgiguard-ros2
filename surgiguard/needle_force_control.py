"""Bounded synthetic contact-force admittance; no clinical or hardware use."""
import numpy as np

def advance(offset, force, target, dt, *, gain=.015, limit=.004, speed=.008):
    """Positive offset advances toward the surrogate along world +Z."""
    vals=np.array([offset,force,target,dt,gain,limit,speed])
    if not np.isfinite(vals).all() or min(force,target,gain)<0 or min(dt,limit,speed)<=0 or abs(offset)>limit:
        raise ValueError("invalid force controller state")
    return float(np.clip(offset+dt*np.clip(gain*(target-force),-speed,speed),-limit,limit))

def recovery_step(offset, force, target, dt):
    """Bounded seek/release policy for the synthetic world-Z surrogate."""
    # Validate inputs even for the explicit zero-target release branch.
    advance(offset, force, target, dt)
    if target == 0:
        return float(np.sign(offset) * max(0., abs(offset)-.004*dt))
    if force < .001:
        return float(min(.004, offset + .004*dt))
    return advance(offset, force, target, dt, gain=.05)

def recovery_target(k):
    # Deliberate release command, then reacquisition. Not an external disturbance.
    return .08 if 250 <= k < 2000 or 2500 <= k < 4500 else 0.

def disturbance_load(k, amplitude=-.12):
    """Known opposing force pulse on passive slide, in generalized newtons."""
    return amplitude if 2000 <= k < 2250 else 0.

def disturbance_metrics(a, dt):
    """Summarize external-load response without conflating release and recovery."""
    before=a[1750:2000,2]
    pulse=a[2000:2250,2]
    after=a[2250:,2]
    hits=np.flatnonzero(after>=.001)
    settled=np.convolve((np.abs(after-.08)<=.008).astype(int),np.ones(100,dtype=int),mode="valid")
    stable=np.flatnonzero(settled==100)
    return dict(pre_pulse_mean_N=float(before.mean()), pulse_min_N=float(pulse.min()),
                pulse_peak_N=float(pulse.max()), post_pulse_rmse_N=float(np.sqrt(np.mean((after-.08)**2))),
                post_pulse_contact_latency_s=float((hits[0]+1)*dt) if hits.size else None,
                post_pulse_band_entry_s=float((stable[0]+1)*dt) if stable.size else None,
                post_pulse_peak_N=float(after.max()))

def run(mj,m,frame=None,*,recovery=False,disturbance=False,pulse_load=-.12):
    if not np.isfinite(pulse_load) or abs(pulse_load)>.12: raise ValueError('pulse outside registered synthetic bound')
    if recovery and disturbance: raise ValueError('select one experiment')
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
    for k in range(4500 if recovery or disturbance else 2000):
        target=recovery_target(k) if recovery else (.08 if k>=250 else 0.)
        offset=(recovery_step if recovery or disturbance else advance)(offset,force,target,m.opt.timestep)
        desired=start+np.array([0.,0.,offset])
        q=solve_tip(mj,m,ref,site,desired)[:16]
        d.ctrl[:]=np.clip(d.qfrc_bias[:16]-d.qfrc_passive[:16]+KP*(q-d.qpos[:16])-KD*d.qvel[:16],m.actuator_ctrlrange[:,0],m.actuator_ctrlrange[:,1])
        if disturbance:
            d.qfrc_applied[-1]=disturbance_load(k,pulse_load)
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
    import argparse, json, subprocess
    parser=argparse.ArgumentParser(); group=parser.add_mutually_exclusive_group()
    group.add_argument('--recovery',action='store_true'); group.add_argument('--disturbance',action='store_true')
    args=parser.parse_args(); recovery=args.recovery; disturbance=args.disturbance
    from pathlib import Path
    from surgiguard.needle_mount import contact_model
    out=Path("results/needle_force_disturbance" if disturbance else "results/needle_force_recovery" if recovery else "results/needle_force_control"); out.mkdir(parents=True,exist_ok=True)
    media=Path("media/needle_force_disturbance" if disturbance else "media/needle_force_recovery" if recovery else "media/needle_force_control"); media.mkdir(parents=True,exist_ok=True)
    mj,m=contact_model(out/"model.xml")
    cam=mj.MjvCamera(); mj.mjv_defaultCamera(cam)
    cam.lookat[:]=[-.09,0,.12]; cam.distance=.30; cam.azimuth=90; cam.elevation=-15
    r=mj.Renderer(m,height=600,width=800)
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","800x600","-r","25","-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p",str(media/("v0.46.0_force_disturbance.mp4" if disturbance else "v0.45.0_force_recovery.mp4" if recovery else "v0.44.0_force_control.mp4"))],stdin=subprocess.PIPE)
    try:
        def frame(d):
            r.update_scene(d,camera=cam); p.stdin.write(r.render().tobytes())
        a=run(mj,m,frame,recovery=recovery,disturbance=disturbance)
    finally:
        r.close(); p.stdin.close(); status=p.wait()
    if status: raise RuntimeError("video failed")
    np.savetxt(out/"trace.csv",a,delimiter=",",header="time_s,target_N,force_N,offset_m,mount_m",comments="")
    active=a[:,1]>0
    e=a[active,2]-a[active,1]
    summary=dict(rmse_N=float(np.sqrt(np.mean(e**2))),peak_N=float(a[:,2].max()),overshoot_N=float(max(0,e.max())),contact_fraction=float(np.mean(a[active,2]>0)),saturation_fraction=float(np.mean(np.abs(a[:,3])>=.004-1e-9)),scope="exploratory scalar normal-force feedback, no tracking acceptance claim")
    if recovery:
        release=a[2000:2500]; reacquire=a[2500:]; contact=np.flatnonzero(reacquire[:,2]>=.001)
        summary.update(release_end_force_N=float(release[-1,2]), release_end_offset_m=float(release[-1,3]), reacquire_latency_s=float((contact[0]+1)*m.opt.timestep) if contact.size else None, reacquire_peak_N=float(reacquire[:,2].max()), reacquire_rmse_N=float(np.sqrt(np.mean((reacquire[:,2]-reacquire[:,1])**2))))
    if disturbance:
        from surgiguard.haptic_cue import trace_cue
        cue = np.asarray(trace_cue(a[:,2], m.opt.timestep))
        np.savetxt(out/"haptic_trace.csv", np.column_stack((a[:,0], a[:,2], cue)), delimiter=",", header="time_s,contact_N,cue_N", comments="")
        summary.update(haptic_peak_abs_N=float(np.max(np.abs(cue))), haptic_peak_slew_N_s=float(np.max(np.abs(np.diff(np.r_[0.,cue])))/m.opt.timestep))
        summary.update(disturbance_metrics(a,m.opt.timestep))
        np.savetxt(out/"applied_load.csv",np.column_stack((a[:,0], [disturbance_load(k) for k in range(len(a))])),delimiter=",",header="time_s,applied_slide_force_N",comments="")
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(summary)

if __name__=="__main__": main()


def matched_trace_metrics(control, loaded, dt):
    """Compare paired registered traces; caller supplies zero-load control first."""
    from surgiguard.haptic_cue import trace_cue
    control, loaded = np.asarray(control), np.asarray(loaded)
    if not np.isfinite(dt) or not np.isclose(dt, .002, rtol=0, atol=1e-12):
        raise ValueError("registered timestep must be 0.002 s")
    for a in (control, loaded):
        if a.shape != (4500, 5) or not np.isfinite(a).all() or np.any(a[:, 2] < 0):
            raise ValueError("invalid registered force trace")
        if not np.allclose(a[:, 0], dt*np.arange(1, 4501), rtol=0, atol=1e-8):
            raise ValueError("invalid sample clock")
        if not np.array_equal(a[:, 1], np.r_[np.zeros(250), np.full(4250, .08)]):
            raise ValueError("invalid target schedule")
    if not np.allclose(control[:2000], loaded[:2000], rtol=0, atol=1e-8):
        raise ValueError("unmatched pre-pulse state")
    delta = loaded[:, 2] - control[:, 2]
    cue_delta = np.asarray(trace_cue(loaded[:, 2], dt)) - trace_cue(control[:, 2], dt)
    def rmse(x):
        return float(np.sqrt(np.mean(x*x)))
    return dict(pulse_force_delta_rmse_N=rmse(delta[2000:2250]),
                post_force_delta_rmse_N=rmse(delta[2250:]),
                pulse_cue_delta_rmse_N=rmse(cue_delta[2000:2250]),
                post_cue_delta_rmse_N=rmse(cue_delta[2250:]))
