"""Swept joint-interpolation certificate and asymmetric reference search.

Synthetic dual-arm research only. Certificates cover the straight joint-space
interpolant between supplied configurations, not unknown continuous dynamics.
"""
import argparse
import json
from pathlib import Path
import subprocess
from time import perf_counter

import numpy as np

from surgiguard.dual_articulated import setup, home, step, clearance, cross_contacts
from surgiguard.predictive_dual import (
    govern, choose_candidate, desired_at, HOME_PAIR, MARGIN, CONTROL_STEPS,
    HORIZON_STEPS, PREDICT_SAMPLE_STEPS,
)

MODES = ("symmetric", "swept_asymmetric")
# A model-specific conservative radius: 0.20 shaft + 0.16 maximum
# insertion + 0.024 wrist + 0.020 jaw + 0.006 offset + 0.004 radius
# < 0.5 m, also larger than all proximal frame dimensions.
RADIUS_M = .5
RESERVE_M = .002
SCALES = (1., .75, .5, .25, 0.)


def relative_travel(q0, q1, radius=RADIUS_M):
    """Sum of arm point-travel bounds along a linear joint interpolant."""
    a, b = np.asarray(q0, float), np.asarray(q1, float)
    if a.shape != (14,) or b.shape != (14,) or not np.isfinite([a,b]).all() or not np.isfinite(radius) or radius <= 0:
        raise ValueError("invalid interpolation inputs")
    delta = np.abs(b-a)
    return float(delta[[2,9]].sum() + radius*np.delete(delta,[2,9]).sum())


def interval_bound(q0, q1, g0, g1):
    """Lower bound on unsigned shape separation along linear q interpolation.

    Endpoint AABB overlap proxies remain valid lower bounds (nonpositive)
    on unsigned shape distance. Negative returned values mean uncertified.
    """
    if not np.isfinite([g0,g1]).all():
        raise ValueError("invalid endpoint gaps")
    length = relative_travel(q0,q1)
    return float(max(g0-length, g1-length, (g0+g1-length)/2))


def asymmetric_candidates(desired):
    desired = np.asarray(desired, float)
    if desired.shape != (14,) or not np.isfinite(desired).all():
        raise ValueError("invalid desired")
    # Least squared yaw deviation first, with deterministic ties.
    pairs = sorted(((a,b) for a in SCALES for b in SCALES),
                   key=lambda p: (sum(((1-n)*desired[i])**2 for n,i in zip(p,(0,7))), -min(p), -p[0]))
    for index, (a,b) in enumerate(pairs):
        q = desired.copy()
        q[[0,7]] *= [a,b]
        yield float(index), q
    yield -1., HOME_PAIR.copy()


def forecast_bound(mj, m, live, scratch, groups, q, steps=HORIZON_STEPS):
    mj.mj_resetData(m,scratch)
    scratch.qpos[:] = live.qpos
    scratch.qvel[:] = live.qvel
    scratch.time = live.time
    scratch.ctrl[:] = live.ctrl
    scratch.qacc_warmstart[:] = live.qacc_warmstart
    mj.mj_forward(m,scratch)
    prev = scratch.qpos.copy()
    gap = clearance(mj,m,scratch,groups)
    worst = gap
    for k in range(steps):
        step(mj,m,scratch,q)
        if (k+1) % PREDICT_SAMPLE_STEPS == 0 or k+1 == steps:
            new = clearance(mj,m,scratch,groups)
            worst = min(worst, interval_bound(prev,scratch.qpos,gap,new),new)
            prev, gap = scratch.qpos.copy(), new
    return float(worst)


def swept_govern(mj,m,live,scratch,groups,desired):
    options = ((index,q,forecast_bound(mj,m,live,scratch,groups,q))
               for index,q in asymmetric_candidates(desired))
    return choose_candidate(options,MARGIN+RESERVE_M)


def disturbance(t, fixture):
    """Unmodeled generalized-force pulses; identical across paired modes."""
    f = np.zeros(14)
    if fixture == "pulse":
        if 1.2 <= t < 1.38:
            f[[0,7]] = [.012,-.008]
        if 1.8 <= t < 1.96:
            f[[3,10]] = [.006,-.006]
    elif fixture != "nominal":
        raise ValueError("unknown disturbance fixture")
    return f


def experiment(fixture="pulse", frame=None, duration=4.):
    mj,m,groups = setup()
    states = [home(mj,m),home(mj,m)]
    scratch = mj.MjData(m)
    held = [HOME_PAIR.copy(),HOME_PAIR.copy()]
    decisions = [(0.,False,0.),(0.,False,0.)]
    prev = [d.qpos.copy() for d in states]
    gaps = [clearance(mj,m,d,groups) for d in states]
    rows = [[],[]]
    for k in range(round(duration/m.opt.timestep)):
        for i,d in enumerate(states):
            desired = desired_at(d.time+m.opt.timestep,"offset")
            if k % CONTROL_STEPS == 0:
                start = perf_counter()
                method = swept_govern if i else govern
                _,q,pred,unresolved = method(mj,m,d,scratch,groups,desired)
                decisions[i] = (pred,unresolved,(perf_counter()-start)*1000)
                held[i] = q
            d.qfrc_applied[:] = disturbance(d.time,fixture)
            step(mj,m,d,held[i])
            gap = clearance(mj,m,d,groups)
            bound = interval_bound(prev[i],d.qpos,gaps[i],gap)
            n,force = cross_contacts(mj,m,d,groups)
            pred,unresolved,elapsed = decisions[i]
            rows[i].append([d.time,n,force,gap,bound,pred,float(unresolved),elapsed,
                            *desired,*held[i],*d.qpos,*d.qfrc_applied])
            prev[i],gaps[i] = d.qpos.copy(),gap
        if frame is not None and k % 20 == 19:
            frame(m,states,[r[-1] for r in rows])
    return np.asarray(rows)


def summarize(rows):
    x = np.asarray(rows)
    if x.ndim != 3 or x.shape[0] != 2 or x.shape[2] != 64 or not x.shape[1] or not np.isfinite(x).all():
        raise ValueError("invalid paired telemetry")
    result = {}
    for mode,r in zip(MODES,x):
        err = r[:,8:22]-r[:,36:50]
        durations = r[::CONTROL_STEPS,7]
        result[mode] = {
            "samples":len(r), "contact_samples":int(np.count_nonzero(r[:,1])),
            "peak_force_n":float(r[:,2].max()),
            "min_sampled_aabb_gap_mm":float(1000*r[:,3].min()),
            "min_interpolated_bound_mm":float(1000*r[:,4].min()),
            "uncertified_intervals":int(np.count_nonzero(r[:,4]<MARGIN)),
            "unresolved_samples":int(np.count_nonzero(r[:,6])),
            "yaw_rmse_rad":float(np.sqrt(np.mean(err[:,[0,7]]**2))),
            "insertion_rmse_mm":float(1000*np.sqrt(np.mean(err[:,[2,9]]**2))),
            "decision_time_p50_ms":float(np.percentile(durations,50)),
            "decision_time_p95_ms":float(np.percentile(durations,95)),
            "decision_deadline_misses":int(np.count_nonzero(durations>20.)),
        }
    return result


def render(path):
    import mujoco as mj
    from PIL import Image,ImageDraw,ImageFont
    width,height = 640,480
    camera = mj.MjvCamera()
    mj.mjv_defaultCamera(camera)
    camera.lookat[:] = [0,0,.04]
    camera.distance,camera.azimuth,camera.elevation = .58,90,-15
    proc = subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo",
                             "-pix_fmt","rgb24","-s",f"{2*width}x{height}","-r","25",
                             "-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p",
                             "-movflags","+faststart",str(path)],stdin=subprocess.PIPE)
    renderer = None
    try:
        def frame(m,states,latest):
            nonlocal renderer
            if renderer is None:
                renderer = mj.Renderer(m,height=height,width=width)
            canvas = Image.new("RGB",(2*width,height))
            for i,d in enumerate(states):
                r = latest[i]
                renderer.update_scene(d,camera=camera)
                panel = Image.fromarray(renderer.render())
                draw = ImageDraw.Draw(panel)
                draw.rectangle((0,0,width,93),fill=(16,24,36))
                font = ImageFont.load_default(size=16)
                draw.text((10,7),f"v0.19 | {MODES[i]} | t={r[0]:.2f}s",font=font,fill="white")
                draw.text((10,28),f"contacts={int(r[1])} | force={r[2]:.2f} N | gap={r[3]*1000:.1f} mm",font=font,fill="white")
                draw.text((10,49),f"interval bound={r[4]*1000:.1f} mm | forecast={r[5]*1000:.1f} mm",font=font,fill="white")
                draw.text((10,70),f"decision={r[7]:.1f} ms | pulse={'ON' if np.any(r[50:]) else 'off'} | unresolved={int(r[6])}",font=font,fill="orange" if r[6] else "white")
                canvas.paste(panel,(i*width,0))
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
    from surgiguard.dual_articulated import NAMES
    p = argparse.ArgumentParser()
    p.add_argument("--no-video",action="store_true")
    args = p.parse_args()
    out,media = Path("results/swept_dual"),Path("media/swept_dual")
    out.mkdir(parents=True,exist_ok=True)
    media.mkdir(parents=True,exist_ok=True)
    header = ["time_s","contacts","force_n","gap_m","interval_bound_m","forecast_m","unresolved","decision_ms"] + [f"{p}_{n}" for p in ("desired","applied","position","external_force") for n in NAMES]
    result = {}
    for fixture in ("nominal","pulse"):
        rows = render(media/"v0.19.0_swept_dual.mp4") if fixture=="pulse" and not args.no_video else experiment(fixture)
        result[fixture] = summarize(rows)
        for mode,r in zip(MODES,rows):
            np.savetxt(out/f"{fixture}_{mode}.csv",r,delimiter=",",header=",".join(header),comments="")
    payload = {"scope":"synthetic linear joint interpolation only","radius_m":RADIUS_M,
               "margin_mm":1000*MARGIN,"forecast_reserve_mm":1000*RESERVE_M,"fixtures":result}
    (out/"summary.json").write_text(json.dumps(payload,indent=2)+"\n")
    print(json.dumps(payload))


if __name__=="__main__":
    main()
