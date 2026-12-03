"""Corrected active/passive braking experiment for the original 3-DOF MJCF.

Simulation only. The legacy brake_calibration module is retained unchanged
as a historical passive-dynamics baseline, not active-braking evidence.
"""
import itertools
import json
from pathlib import Path

import numpy as np

from .brake_calibration import DECEL, DAMP, THRESHOLD

MODES = ('passive', 'active')
HEADER = 't,yaw,pitch,insertion,vyaw,vpitch,vinsertion,ctrl_yaw,ctrl_pitch,ctrl_insertion,force_yaw,force_pitch,force_insertion,requested_saturated,applied_saturated'


def command_and_step(model, data, engine, braking, mode):
    """Refresh state, write actual control before stepping, return input evidence."""
    if mode not in MODES:
        raise ValueError('unknown braking mode')
    engine.mj_forward(model, data)
    raw = np.asarray(data.qfrc_bias-data.qfrc_passive, dtype=float)
    if braking:
        raw = raw-DAMP*data.qvel
    bounds = np.asarray(model.actuator_ctrlrange, dtype=float)
    if raw.shape != (3,) or bounds.shape != (3,2) or not np.isfinite(raw).all() or not np.isfinite(bounds).all() or np.any(bounds[:,0] > 0) or np.any(bounds[:,1] < 0):
        raise ValueError('invalid direct motor command or limits')
    clipped = np.clip(raw,bounds[:,0],bounds[:,1])
    requested_saturated = bool(np.any(np.abs(raw-clipped)>1e-12))
    data.ctrl[:] = clipped if mode == 'active' else 0.
    applied = data.ctrl.copy()
    engine.mj_step(model,data)
    return applied, data.actuator_force.copy(), requested_saturated, bool(mode == 'active' and requested_saturated)


def summarize(trace, velocity, delay, dt, dwell=.1):
    x = np.asarray(trace,float)
    velocity = np.asarray(velocity,float)
    if (x.ndim!=2 or x.shape[1]!=15 or len(x)<2 or not np.isfinite(x).all()
            or velocity.shape!=(3,) or not np.isfinite(velocity).all()
            or not np.isfinite([delay,dt,dwell]).all() or dt<=0 or delay<0 or dwell<=0):
        raise ValueError('invalid braking trace')
    if abs(x[0,0])>1e-10 or not np.allclose(np.diff(x[:,0]),dt,rtol=1e-7,atol=1e-10) or delay>x[-1,0]:
        raise ValueError('missing or irregular samples')
    travel = np.max(np.abs(x[:,1:4]-x[0,1:4]),axis=0)
    prediction = np.abs(velocity)*delay+velocity**2/(2*DECEL)
    excited = np.abs(velocity)>0
    quiet = np.all(np.abs(x[:,4:7])<=THRESHOLD,axis=1)&(x[:,0]>=delay-1e-10)
    bad = np.flatnonzero(~quiet)
    first = int(bad[-1]+1) if len(bad) else 0
    duration = float(x[-1,0]-x[first,0]) if first<len(x) else 0.
    return dict(travel=travel.tolist(), predicted=prediction.tolist(), excited=excited.tolist(),
                exceeds=bool(np.any(travel[excited]>prediction[excited]+1e-9)),
                terminal_quiet_s=duration, settled=bool(duration+1e-10>=dwell),
                requested_saturated_steps=int(x[:,13].sum()), applied_saturated_steps=int(x[:,14].sum()),
                max_abs_ctrl=np.max(np.abs(x[:,7:10]),axis=0).tolist(),
                max_abs_actuator_force=np.max(np.abs(x[:,10:13]),axis=0).tolist())


def trial(source, velocity, delay, pose, mode):
    import mujoco as mj
    velocity,pose = np.asarray(velocity,float),np.asarray(pose,float)
    if mode not in MODES or velocity.shape!=(3,) or pose.shape!=(3,) or not np.isfinite([velocity,pose]).all() or not np.any(velocity) or not np.isfinite(delay) or delay<0:
        raise ValueError('invalid trial')
    model = mj.MjModel.from_xml_string(source)
    if (model.nq,model.nv,model.nu)!=(3,3,3):
        raise ValueError('expected original direct-drive gimbal')
    # The bias compensation assumes one unit-gear, unit-gain motor per DOF.
    if (not np.array_equal(model.actuator_trnid[:,0],np.arange(3)) or
            not np.allclose(model.actuator_gear[:,0],1.) or
            not np.all(model.actuator_ctrllimited)):
        raise ValueError('unexpected motor mapping')
    dt = float(model.opt.timestep)
    n_delay = round(delay/dt)
    if abs(n_delay*dt-delay)>1e-10 or abs(round(.8/dt)*dt-.8)>1e-10:
        raise ValueError('duration must align with timestep')
    data = mj.MjData(model)
    data.qpos[:],data.qvel[:] = pose,velocity
    rows = [[0.,*data.qpos,*data.qvel,*np.zeros(8)]]
    for k in range(n_delay+round(.8/dt)):
        applied,force,requested,saturated = command_and_step(model,data,mj,k>=n_delay,mode)
        rows.append([data.time,*data.qpos,*data.qvel,*applied,*force,int(requested),int(saturated)])
    x = np.asarray(rows)
    return x,dict(mode=mode,velocity=velocity.tolist(),pose=pose.tolist(),delay=delay,**summarize(x,velocity,delay,dt))


def fixtures():
    for axis,sign,level,delay,pose in itertools.product(range(3),(-1,1),(.5,1.),(0.,.02,.04),((0.,0.,.105),(.25,-.2,.105))):
        v = np.zeros(3);v[axis]=sign*level*(.6 if axis<2 else .02)
        yield f'single_{axis}',v,delay,pose
    for sign,delay,pose in itertools.product((-1,1),(0.,.02,.04),((0.,0.,.105),(.25,-.2,.105))):
        yield 'coupled',sign*np.array([.6,-.6,.02]),delay,pose


def main():
    import argparse
    p = argparse.ArgumentParser();p.add_argument('--no-video',action='store_true');a=p.parse_args()
    source=Path('models/gimbal.xml').read_text()
    out=Path('results/brake_active');media=Path('media/brake_active')
    out.mkdir(parents=True,exist_ok=True);media.mkdir(parents=True,exist_ok=True)
    records=[];example={}
    for i,(kind,v,delay,pose) in enumerate(fixtures()):
        for mode in MODES:
            x,r=trial(source,v,delay,pose,mode)
            np.savetxt(out/f'{i:03}_{mode}.csv',x,delimiter=',',header=HEADER,comments='')
            records.append(dict(fixture=i,kind=kind,**r))
            if kind=='coupled' and not example.get(mode):
                example[mode]=(x,r)
    groups={m:dict(trials=sum(r['mode']==m for r in records),exceeds=sum(r['mode']==m and r['exceeds'] for r in records),unsettled=sum(r['mode']==m and not r['settled'] for r in records),applied_saturated_steps=sum(r['applied_saturated_steps'] for r in records if r['mode']==m)) for m in MODES}
    (out/'summary.json').write_text(json.dumps(dict(source='synthetic native MuJoCo direct-drive gimbal',groups=groups,trials=records),indent=2)+'\n');print(json.dumps(groups))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation,FFMpegWriter
    from .rcm import direction,tip
    fig,axes=plt.subplots(3,1,figsize=(9,7),layout='constrained')
    for mode,(x,r) in example.items():
        for j,ax in enumerate(axes):
            ax.plot(x[:,0],x[:,4+j],label=mode);ax.set(ylabel='m/s' if j==2 else 'rad/s',title=('Yaw','Pitch','Insertion')[j]);ax.legend()
    axes[-1].set(xlabel='Time (s)');fig.savefig(media/'v0.15.0_velocity.png');plt.close(fig)
    if a.no_video:return
    fig=plt.figure(figsize=(10,5));axes=[fig.add_subplot(1,2,i+1,projection='3d') for i in range(2)];lines=[]
    for ax in axes:
        ax.set(xlim=(-100,100),ylim=(-100,100),zlim=(-150,150),xlabel='X mm',ylabel='Y mm',zlabel='Z mm');ax.view_init(24,-60);ax.scatter([0],[0],[0]);lines.append(ax.plot([],[],[],lw=4)[0])
    def update(k):
        for ax,line,mode in zip(axes,lines,MODES):
            x,r=example[mode];q=x[k,1:4];end=tip(q);start=end-.2*direction(q)
            line.set_data_3d(*(1000*np.array([start,end])).T);ax.set_title(f'{mode} | t={x[k,0]:.3f}s\nyaw effort={x[k,7]:.3f} Nm; insertion={x[k,9]:.3f} N')
        fig.suptitle('MuJoCo telemetry | paired coupled braking')
    FuncAnimation(fig,update,frames=range(0,len(example['active'][0]),5),interval=40).save(media/'v0.15.0_active_vs_passive.mp4',writer=FFMpegWriter(fps=25));plt.close(fig)


if __name__=='__main__':main()
