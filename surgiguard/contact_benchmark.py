"""Native MuJoCo, synthetic axial tip contact experiment; offline only."""
import argparse
import csv
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np

TIP_RADIUS = .004
MARGIN = .003
CASES = ((.142, .010), (.145, .012), (.150, .014))
MODES = ('baseline', 'guarded')


def insertion_cap(center, radius, margin=MARGIN):
    if not np.all(np.isfinite([center, radius, margin])) or radius <= 0 or margin < 0:
        raise ValueError('invalid axial geometry')
    cap = center - radius - TIP_RADIUS - margin
    if not .105 <= cap <= .16:
        raise ValueError('initial state or cap outside supported approach')
    return cap


def requested(t):
    if not np.isfinite(t) or t < 0:
        raise ValueError('invalid time')
    u = np.clip(t if t <= 2.5 else 3.5-t, 0., 1.)
    return .105 + .050*u*u*(3-2*u)


def contact_xml(source, center, radius):
    insertion_cap(center, radius)
    root = ET.fromstring(source)
    world = root.find('worldbody')
    slider = root.find(".//body[@name='slider']")
    if world is None or slider is None:
        raise ValueError('missing gimbal world or slider')
    tips = slider.findall("geom[@type='sphere']")
    if len(tips) != 1 or float(tips[0].get('size', 'nan')) != TIP_RADIUS:
        raise ValueError('unexpected tip geometry')
    tips[0].attrib.update(name='contact_tip', contype='1', conaffinity='1')
    ET.SubElement(world, 'geom', name='contact_obstacle', type='sphere',
                  pos=f'0 0 {center:.12g}', size=f'{radius:.12g}',
                  contype='1', conaffinity='1', rgba='0.8 0.2 0.2 0.65')
    return ET.tostring(root, encoding='unicode')


def run(source, center, radius, mode):
    import mujoco as mj
    if mode not in MODES:
        raise ValueError(mode)
    cap = insertion_cap(center, radius)
    model = mj.MjModel.from_xml_string(contact_xml(source, center, radius))
    data = mj.MjData(model)
    if model.nq != 3 or model.nu != 3:
        raise ValueError('unexpected gimbal dimensions')
    data.qpos[:] = [0., 0., .105]
    site = mj.mj_name2id(model, mj.mjtObj.mjOBJ_SITE, 'tip')
    pair = {mj.mj_name2id(model, mj.mjtObj.mjOBJ_GEOM, name)
            for name in ('contact_tip', 'contact_obstacle')}
    if site < 0 or min(pair) < 0:
        raise ValueError('missing contact geometry')
    rows = []
    dt = model.opt.timestep
    for k in range(round(4/dt)):
        target = requested(k*dt)
        effective = min(target, cap) if mode == 'guarded' else target
        mj.mj_forward(model, data)
        error = np.array([0., 0., effective])-data.qpos
        effort = data.qfrc_bias-data.qfrc_passive + np.array([1.,1.,65.])*error - np.array([.1,.1,7.])*data.qvel
        data.ctrl[:] = np.clip(effort, model.actuator_ctrlrange[:,0], model.actuator_ctrlrange[:,1])
        mj.mj_step(model, data)
        mj.mj_forward(model, data)
        force = 0.
        for i in range(data.ncon):
            c = data.contact[i]
            if {c.geom1, c.geom2} == pair:
                wrench = np.zeros(6)
                mj.mj_contactForce(model, data, i, wrench)
                force += max(0., float(wrench[0]))
        xyz = data.site_xpos[site].copy()
        gap = float(np.linalg.norm(xyz-[0.,0.,center])-radius-TIP_RADIUS)
        rows.append(dict(t=float(data.time), requested=float(target), effective=float(effective),
                         x=float(xyz[0]), y=float(xyz[1]), z=float(xyz[2]),
                         clearance=gap, normal_force=force, insertion_effort=float(data.ctrl[2]),
                         guard_active=int(effective<target)))
    if not all(np.all(np.isfinite(list(row.values()))) for row in rows):
        raise RuntimeError('nonfinite simulation telemetry')
    return rows


def summarize(rows):
    return dict(samples=len(rows), peak_normal_force_N=max(r['normal_force'] for r in rows),
                minimum_clearance_mm=1000*min(r['clearance'] for r in rows),
                force_positive_steps=sum(r['normal_force']>1e-6 for r in rows),
                guard_steps=sum(r['guard_active'] for r in rows),
                requested_rmse_mm=float(1000*np.sqrt(np.mean([(r['z']-r['requested'])**2 for r in rows]))))


def main():
    p=argparse.ArgumentParser();p.add_argument('--model',type=Path,default=Path('models/gimbal.xml'));p.add_argument('--out',type=Path,default=Path('results/contact'));p.add_argument('--media',type=Path,default=Path('media/contact'));p.add_argument('--no-video',action='store_true');a=p.parse_args()
    import mujoco
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, FFMpegWriter
    a.out.mkdir(parents=True,exist_ok=True);a.media.mkdir(parents=True,exist_ok=True)
    source=a.model.read_text();groups=[];traces={}
    for case,(center,radius) in enumerate(CASES):
        for mode in MODES:
            rows=run(source,center,radius,mode)
            with (a.out/f'{case}_{mode}.csv').open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
            groups.append(dict(case=case,center_m=center,radius_m=radius,mode=mode,**summarize(rows)))
            if case==1:traces[mode]=rows
    result=dict(engine=mujoco.__version__,source='synthetic axial tip and rigid obstacle',groups=groups)
    (a.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
    fig,axes=plt.subplots(2,1,figsize=(9,6),layout='constrained')
    for mode,rows in traces.items():
        t=[r['t'] for r in rows];axes[0].plot(t,[1000*r['clearance'] for r in rows],label=mode);axes[1].plot(t,[r['normal_force'] for r in rows],label=mode)
    axes[0].axhline(0,color='k',ls='--');axes[0].set(ylabel='Geometric clearance (mm)');axes[1].set(xlabel='Time (s)',ylabel='Engine normal force (N)');axes[0].legend();axes[1].legend();fig.savefig(a.media/'comparison.png',dpi=160);plt.close(fig)
    if a.no_video:return
    fig=plt.figure(figsize=(11,5));axs=[fig.add_subplot(1,2,i+1,projection='3d') for i in range(2)];lines=[];center,radius=CASES[1]
    u,v=np.meshgrid(np.linspace(0,2*np.pi,32),np.linspace(0,np.pi,20));x=1000*radius*np.cos(u)*np.sin(v);y=1000*radius*np.sin(u)*np.sin(v);z=1000*(center+radius*np.cos(v))
    for ax in axs:
        ax.plot_surface(x,y,z,color='tomato',alpha=.5);ax.set(xlim=(-40,40),ylim=(-40,40),zlim=(0,170),xlabel='X (mm)',ylabel='Y (mm)',zlabel='Z (mm)');ax.set_box_aspect((1,1,2));lines.append(ax.plot([],[],[],lw=5,marker='o')[0])
    def update(k):
        for ax,line,mode in zip(axs,lines,MODES):
            r=traces[mode][k];end=1000*np.array([r['x'],r['y'],r['z']]);line.set_data_3d(*np.array([np.zeros(3),end]).T);ax.set_title(f"{mode}: {r['normal_force']:.2f} N, gap {1000*r['clearance']:.1f} mm")
        fig.suptitle(f"MuJoCo telemetry visualization | t={traces['baseline'][k]['t']:.2f} s")
    ani=FuncAnimation(fig,update,frames=range(0,len(traces['baseline']),40),interval=80);ani.save(a.media/'approach.mp4',writer=FFMpegWriter(fps=12,bitrate=1400));plt.close(fig)


if __name__=='__main__':main()
