"""Selective native needle contact against a fixed synthetic compliant obstacle.
Rigid virtual grasp remains; this is not a tissue or puncture model.
"""
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from surgiguard.needle_task import build, cartesian_target, solve_tip
from surgiguard.modular_twin import setup, HOME, KP, KD, NAMES

def contact_model(path, offset=(0.,0.,.006)):
    offset = np.asarray(offset, dtype=float)
    if offset.shape != (3,) or not np.isfinite(offset).all():
        raise ValueError("mount offset must be a finite Cartesian three-vector")
    build(path)
    mj,m=setup(path)
    d=mj.MjData(m); d.qpos[:16]=HOME
    d.mocap_pos[:]=[[0,.3,.15],[0,-.3,.15]]
    mj.mj_forward(m,d)
    site=mj.mj_name2id(m,mj.mjtObj.mjOBJ_SITE,"needle_tip")
    if site < 0:
        raise RuntimeError("missing needle tip site")
    tip=d.site_xpos[site].copy()
    if not np.isfinite(tip).all():
        raise RuntimeError("nonfinite needle tip position")
    root=ET.parse(path).getroot()
    for g in root.findall(".//body[@name='virtual_needle']/geom"):
        g.set("contype","4"); g.set("conaffinity","4")
    body=ET.SubElement(root.find("worldbody"),"body",name="compliant_mount",pos=" ".join(map(str,tip+offset)))
    ET.SubElement(body,"joint",name="mount_slide",type="slide",axis="0 0 1",stiffness="80",damping=".4",range="-.015 .015",limited="true")
    ET.SubElement(body,"geom",name="contact_surrogate",mass=".01",
                  type="sphere",size=".003",pos="0 0 0",
                  contype="4",conaffinity="4",solref=".02 1",rgba=".9 .3 .2 .7")
    ET.ElementTree(root).write(path,encoding="unicode")
    # Keep the strict robot-only loader unchanged; validate this separate layout.
    m=mj.MjModel.from_xml_path(str(path))
    names=tuple(mj.mj_id2name(m,mj.mjtObj.mjOBJ_JOINT,i) for i in range(m.njnt))
    if (m.nq,m.nv,m.nu,m.nmocap)!=(17,17,16,2) or names!=NAMES+('mount_slide',):
        raise ValueError('unexpected passive mount layout')
    if not np.array_equal(m.actuator_trnid[:,0],np.arange(16)) or not np.allclose(m.actuator_gear[:,0],1):
        raise ValueError('incorrect robot actuator mapping')
    if not np.array_equal(m.jnt_qposadr,np.arange(17)) or not np.array_equal(m.jnt_dofadr,np.arange(17)):
        raise ValueError('unexpected joint addresses')
    return mj,m

def measure(mj,m,frame=None,*,physics_rate=False):
    obstacle=mj.mj_name2id(m,mj.mjtObj.mjOBJ_GEOM,"contact_surrogate")
    if obstacle < 0:
        raise RuntimeError("missing contact surrogate geometry")
    samples=[]
    def observe(d):
        force=0.; count=0
        for i in range(d.ncon):
            c=d.contact[i]
            if obstacle not in (c.geom1,c.geom2): continue
            wrench=np.zeros(6); mj.mj_contactForce(m,d,i,wrench)
            normal=float(wrench[0])
            if not np.isfinite(normal):
                raise RuntimeError("nonfinite contact normal force")
            force+=max(0.,normal); count+=1
        samples.append([d.time,count,force,d.qpos[-1]])
        if frame is not None and (not physics_rate or len(samples)%20==0): frame(d)
    trace=run_mount(mj,m,frame=observe,observe_every=1 if physics_rate else 20)
    if not samples:
        raise RuntimeError("missing contact telemetry samples")
    contacts=np.asarray(samples)
    if not np.isfinite(contacts).all(): raise RuntimeError("nonfinite contact telemetry")
    if trace.ndim != 2 or trace.shape[1] != 8:
        raise RuntimeError("invalid mount trajectory layout")
    stride = 1 if physics_rate else 20
    expected = len(trace)//stride
    if len(trace) % stride:
        raise RuntimeError("incomplete mount observation interval")
    if len(contacts) != expected:
        raise RuntimeError("incomplete contact telemetry samples")
    if not np.allclose(contacts[:,0], trace[stride-1::stride,0], rtol=0., atol=1e-9):
        raise RuntimeError("contact telemetry timestamps do not match trajectory")
    if not np.isfinite(trace[:,0]).all() or trace[0,0] <= 0 or np.any(np.diff(trace[:,0]) <= 0):
        raise RuntimeError("invalid trajectory timestamps")
    if not np.isfinite(trace[:,1:7]).all():
        raise RuntimeError("nonfinite trajectory positions")
    totals = trace[:,7]
    if not np.isfinite(totals).all() or np.any(totals < 0) or np.any(totals != np.floor(totals)):
        raise RuntimeError("invalid total trajectory contact count")
    if np.any(contacts[:,1] > totals[stride-1::stride]):
        raise RuntimeError("surrogate contact count exceeds total trajectory contacts")
    return trace,contacts

def run_mount(mj,m,frame=None,*,observe_every=20):
    if isinstance(observe_every, (bool, np.bool_)) or not isinstance(observe_every, (int, np.integer)) or observe_every <= 0:
        raise ValueError("observe_every must be a positive integer")
    dt=m.opt.timestep
    if not np.isfinite(dt) or dt <= 0:
        raise ValueError("mount timestep must be finite and positive")
    d=mj.MjData(m); d.qpos[:16]=HOME
    d.mocap_pos[:]=[[0,.3,.15],[0,-.3,.15]]
    mj.mj_forward(m,d)
    s=mj.mj_name2id(m,mj.mjtObj.mjOBJ_SITE,"needle_tip")
    if s < 0:
        raise RuntimeError("missing needle tip site")
    start=d.site_xpos[s].copy()
    if not np.isfinite(start).all():
        raise RuntimeError("nonfinite initial needle tip position")
    ref=mj.MjData(m); ref.qpos[:16]=HOME; ref.mocap_pos[:]=d.mocap_pos
    rows=[]
    for k in range(2000):
        t=(k+1)*dt
        desired=cartesian_target(start,t)
        target=solve_tip(mj,m,ref,s,desired)[:16]
        if not np.isfinite(target).all():
            raise RuntimeError("nonfinite mount IK target")
        command=d.qfrc_bias[:16]-d.qfrc_passive[:16]+KP*(target-d.qpos[:16])-KD*d.qvel[:16]
        if not np.isfinite(command).all():
            raise RuntimeError("nonfinite mount controller command")
        d.ctrl[:]=np.clip(command,m.actuator_ctrlrange[:,0],m.actuator_ctrlrange[:,1])
        mj.mj_step(m,d); mj.mj_forward(m,d)
        if not np.isclose(d.time,t,rtol=0.,atol=dt*1e-6):
            raise RuntimeError("mount simulation clock diverged from expected timestep")
        rows.append(np.r_[d.time,desired,d.site_xpos[s],d.ncon])
        if frame is not None and (k+1)%observe_every==0: frame(d)
    x=np.asarray(rows)
    if not np.isfinite(x).all(): raise RuntimeError("nonfinite trace")
    return x

def validate_contact_control(contacts, expected):
    """Require the expected force outcome for a synthetic contact control."""
    if contacts.ndim != 2 or contacts.shape[1] != 4 or len(contacts) == 0:
        raise RuntimeError("invalid contact control layout")
    if not np.isfinite(contacts).all() or np.any(contacts[:,2] < 0):
        raise RuntimeError("invalid contact control telemetry")
    counts = contacts[:,1]
    if np.any(counts < 0) or np.any(counts != np.floor(counts)) or np.any((counts == 0) & (contacts[:,2] > 0)):
        raise RuntimeError("invalid contact control count")
    times = contacts[:,0]
    if times[0] <= 0 or np.any(times[1:] <= times[:-1]):
        raise RuntimeError("invalid contact control timestamps")
    if bool(np.any(contacts[:,2] > 0)) != expected:
        raise RuntimeError("positive contact control failed" if expected
                           else "negative contact control failed")


def write_mount_pipe_frame(stream, payload, *, timeout=30):
    """Bound raw pipe writes where nonblocking pipe support is available."""
    import io
    import os
    import select
    import time
    if not np.isfinite(timeout) or timeout <= 0:
        raise ValueError("mount encoder timeout must be finite and positive")
    if os.name == "nt" and isinstance(stream, io.FileIO):
        # Python 3.12+ supports nonblocking Windows anonymous pipes.
        import sys
        if sys.version_info >= (3, 12):
            return write_windows_pipe_frame(stream, payload, timeout=timeout)
        raise RuntimeError("bounded Windows mount encoder requires Python 3.12 or newer")
    if os.name != "posix" or not isinstance(stream, io.FileIO):
        return write_encoder_frame(stream, payload, timeout=timeout)
    fd = stream.fileno()
    blocking = os.get_blocking(fd)
    deadline = time.monotonic() + timeout
    remaining = memoryview(payload)
    if not remaining.c_contiguous:
        raise RuntimeError("noncontiguous mount encoder frame")
    remaining = remaining.cast("B")
    if not remaining:
        raise RuntimeError("empty mount encoder frame")
    os.set_blocking(fd, False)
    try:
        while remaining:
            budget = deadline - time.monotonic()
            if budget <= 0:
                raise RuntimeError("mount encoder frame write timed out")
            try:
                ready = select.select([], [fd], [], budget)[1]
            except InterruptedError:
                continue
            if not ready or time.monotonic() >= deadline:
                raise RuntimeError("mount encoder frame write timed out")
            try:
                written = os.write(fd, remaining)
            except (BlockingIOError, InterruptedError):
                continue
            if not 0 < written <= len(remaining):
                raise RuntimeError("incomplete mount encoder frame write")
            remaining = remaining[written:]
            if time.monotonic() >= deadline:
                raise RuntimeError("mount encoder frame write timed out")
    finally:
        os.set_blocking(fd, blocking)


def write_windows_pipe_frame(stream, payload, *, timeout=30):
    """Poll a nonblocking Windows raw pipe (Python 3.12 or newer)."""
    import os
    import time
    if not np.isfinite(timeout) or timeout <= 0:
        raise ValueError("mount encoder timeout must be finite and positive")
    remaining = memoryview(payload)
    if not remaining.c_contiguous:
        raise RuntimeError("noncontiguous mount encoder frame")
    remaining = remaining.cast("B")
    if not remaining:
        raise RuntimeError("empty mount encoder frame")
    fd = stream.fileno()
    blocking = os.get_blocking(fd)
    deadline = time.monotonic() + timeout
    os.set_blocking(fd, False)
    try:
        while remaining:
            budget = deadline - time.monotonic()
            if budget <= 0:
                raise RuntimeError("mount encoder frame write timed out")
            try:
                written = os.write(fd, remaining)
            except (BlockingIOError, InterruptedError):
                written = None
            if time.monotonic() >= deadline:
                raise RuntimeError("mount encoder frame write timed out")
            if written is None or (type(written) is int and written == 0):
                time.sleep(min(.005, max(0., deadline - time.monotonic())))
                continue
            if not isinstance(written, int) or isinstance(written, bool) or not 0 < written <= len(remaining):
                raise RuntimeError("incomplete mount encoder frame write")
            remaining = remaining[written:]
    finally:
        os.set_blocking(fd, blocking)


def write_encoder_frame(stream, payload, *, timeout=30):
    """Complete partial raw writes; reject invalid or nonprogressing writes."""
    import time
    if not np.isfinite(timeout) or timeout <= 0:
        raise ValueError("mount encoder timeout must be finite and positive")
    deadline = time.monotonic() + timeout
    remaining = memoryview(payload)
    if not remaining.c_contiguous:
        raise RuntimeError("noncontiguous mount encoder frame")
    remaining = remaining.cast("B")
    if not remaining:
        raise RuntimeError("empty mount encoder frame")
    interrupted = False
    while remaining:
        if time.monotonic() >= deadline:
            raise RuntimeError("mount encoder frame write timed out")
        try:
            written = stream.write(remaining)
        except InterruptedError:
            # An interrupted raw write reports no progress; retry the same bytes.
            if interrupted:
                raise
            interrupted = True
            continue
        interrupted = False
        if not isinstance(written, int) or isinstance(written, bool) or not 0 < written <= len(remaining):
            raise RuntimeError("incomplete mount encoder frame write")
        remaining = remaining[written:]
        if time.monotonic() >= deadline:
            raise RuntimeError("mount encoder frame write timed out")


def wait_encoder(proc):
    """Bound normal encoder shutdown and reject timed-out evidence."""
    import subprocess
    try:
        return proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        try:
            proc.kill()
        except ProcessLookupError:
            # The encoder may exit between the timeout and the kill request.
            pass
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("mount encoder could not be reaped after shutdown timeout") from exc
        raise RuntimeError("mount encoder shutdown timed out") from None


def validate_mount_encoder_runtime():
    """Reject unsupported native encoder runtimes before simulation setup."""
    import os
    import sys
    if os.name == "nt" and sys.version_info < (3, 12):
        raise RuntimeError("bounded Windows mount encoder requires Python 3.12 or newer")


def main():
    import subprocess
    out=Path("results/needle_mount"); out.mkdir(parents=True,exist_ok=True)
    media=Path("media/needle_mount"); media.mkdir(parents=True,exist_ok=True)
    # Invalidate previous qualification evidence before starting a new run.
    (out/"summary.json").unlink(missing_ok=True)
    for artifact in (out/"contact.csv", out/"trace.csv", media/"v0.42.1_needle_mount.mp4"):
        artifact.unlink(missing_ok=True)
    validate_mount_encoder_runtime()
    mj,m=contact_model(out/"contact.xml")
    cam=mj.MjvCamera(); mj.mjv_defaultCamera(cam)
    cam.lookat[:]=[-.09,0,.12]; cam.distance=.30; cam.azimuth=90; cam.elevation=-15
    from tempfile import TemporaryDirectory
    try:
        with TemporaryDirectory(dir=media) as staging:
            staged_video=Path(staging)/"v0.42.1_needle_mount.mp4"
            r=mj.Renderer(m,height=600,width=800)
            try:
                proc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","800x600","-r","25","-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p",str(staged_video)],stdin=subprocess.PIPE,bufsize=0)
            except BaseException:
                r.close()
                raise
            try:
                def frame(d):
                    r.update_scene(d,camera=cam); write_mount_pipe_frame(proc.stdin, r.render().tobytes())
                trace,c=measure(mj,m,frame)
            finally:
                try:
                    r.close()
                finally:
                    try:
                        proc.stdin.close()
                    finally:
                        status=wait_encoder(proc)
            if status: raise RuntimeError("video failed")
            validate_contact_control(c, True)
            staged_video.replace(media/"v0.42.1_needle_mount.mp4")
        np.savetxt(out/"contact.csv",c,delimiter=",",header="time_s,contact_count,normal_force_sum_N,mount_displacement_m",comments="")
        np.savetxt(out/"trace.csv",trace,delimiter=",")
        summary={"sampled_frames":len(c),"contact_frames":int(np.count_nonzero(c[:,1])),"peak_sampled_normal_force_N":float(c[:,2].max()),"peak_mount_displacement_m":float(np.abs(c[:,3]).max()),"tip_rmse_m":float(np.sqrt(np.mean(np.sum((trace[:,1:4]-trace[:,4:7])**2,axis=1)))),"scope":"rigid grasp; spring-mounted sphere; 25 Hz contact sampling; no puncture or tissue mechanics"}
        # Publish the qualification marker only after a complete write.
        with TemporaryDirectory(dir=out) as staging:
            staged_summary=Path(staging)/"summary.json"
            staged_summary.write_text(json.dumps(summary,indent=2)+"\n")
            staged_summary.replace(out/"summary.json")
    except BaseException:
        for artifact in (out/"summary.json", out/"contact.csv", out/"trace.csv",
                         media/"v0.42.1_needle_mount.mp4"):
            artifact.unlink(missing_ok=True)
        raise
    print(json.dumps(summary))

if __name__=="__main__": main()
