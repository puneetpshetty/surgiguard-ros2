"""Reproducible synthetic shaft-contact challenge and diagnostic visualization."""
import argparse,csv,json
from pathlib import Path
import numpy as np
from .shaft import capsule_clearance,interval_audit

R=.002

def fixture(kind,seed):
    rng=np.random.default_rng(seed)
    offset=rng.uniform(-.015,.015); gap=rng.uniform(.009,.018)
    a=np.array([[-.05,0,0],[.05,0,0],[offset,-.04,gap],[offset,.04,gap]])
    b=a.copy()
    if kind=='sweep_crossing': b[2:,2]=-gap
    elif kind=='shaft_overlap': a[2:,2]=b[2:,2]=rng.uniform(0,.003)
    elif kind=='near_miss': b[2:,2]=rng.uniform(.0042,.006)
    elif kind=='clear': b[2:,2]=gap+.005
    else: raise ValueError(kind)
    return a,b

KINDS=('sweep_crossing','shaft_overlap','near_miss','clear')

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=Path('results/shaft'));p.add_argument('--media',type=Path,default=Path('media'));p.add_argument('--seeds',type=int,default=32);p.add_argument('--no-video',action='store_true');args=p.parse_args()
    if args.seeds<1: raise ValueError('positive seed count required')
    args.out.mkdir(parents=True,exist_ok=True);args.media.mkdir(parents=True,exist_ok=True)
    rows=[]
    for kind in KINDS:
        for seed in range(args.seeds):
            a,b=fixture(kind,seed)
            tip=min(np.linalg.norm(x[1]-x[3])-2*R for x in (a,b))
            endpoints=min(capsule_clearance(*x,R,R) for x in (a,b))
            audit=interval_audit(a,b,R,R,32); robust=interval_audit(a,b,R,R,32,.001)
            # Exact reference: perpendicular crossing segments with constant xy endpoints.
            z0,z1=a[2,2],b[2,2]; exact=(0. if z0*z1<=0 else min(abs(z0),abs(z1)))-2*R
            rows.append(dict(kind=kind,seed=seed,tip_endpoint=tip,shaft_endpoint=endpoints,sampled_min=audit.sampled_min,lower=audit.lower_bound,robust_lower=robust.lower_bound,exact=exact))
    with (args.out/'episodes.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary={}
    for kind in KINDS:
        group=[r for r in rows if r['kind']==kind]
        summary[kind]={key:int(sum(r[key]<0 for r in group)) for key in ('tip_endpoint','shaft_endpoint','sampled_min','lower','robust_lower','exact')}
    manifest={'source':'synthetic analytic perpendicular capsule fixtures','seeds':args.seeds,'episodes':len(rows),'radius_m':R,'subdivisions':32,'uncertainty_m':.001,'negative_counts':summary,'max_lower_bound_excess_m':max(r['lower']-r['exact'] for r in rows)}
    (args.out/'summary.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest,indent=2))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation,FFMpegWriter
    fig,ax=plt.subplots(figsize=(10,4.8),layout='constrained');x=np.arange(len(KINDS));keys=('tip_endpoint','shaft_endpoint','lower','robust_lower','exact')
    for i,key in enumerate(keys):ax.bar(x+(i-2)*.16,[summary[k][key] for k in KINDS],.16,label=key)
    ax.set(xticks=x,xticklabels=KINDS,ylabel='Flagged episodes',title='SurgiGuard | Synthetic shaft-contact detection');ax.legend(ncol=3);fig.savefig(args.media/'shaft_comparison.png',dpi=150);plt.close(fig)
    if args.no_video:return
    a,b=fixture('sweep_crossing',0);fig=plt.figure(figsize=(9,5));ax=fig.add_subplot(projection='3d');ax.set(xlim=(-55,55),ylim=(-55,55),zlim=(-25,25),xlabel='X (mm)',ylabel='Y (mm)',zlabel='Z (mm)');ax.view_init(24,-56)
    arm1,=ax.plot([],[],[],lw=5,label='shaft A centerline');arm2,=ax.plot([],[],[],lw=5,label='shaft B centerline');ax.legend();title=ax.set_title('')
    def update(t):
        x=a+t*(b-a);arm1.set_data_3d(*(x[:2]*1000).T);arm2.set_data_3d(*(x[2:]*1000).T);c=capsule_clearance(*x,R,R);arm2.set_color('red' if c<0 else 'tab:orange');title.set_text(f'Synthetic 3D shaft sweep | t={t:.2f} | clearance={c*1000:.1f} mm');return arm1,arm2,title
    ani=FuncAnimation(fig,update,frames=np.linspace(0,1,61),interval=100);ani.save(args.media/'shaft_sweep.mp4',writer=FFMpegWriter(fps=10,bitrate=1400));plt.close(fig)
if __name__=='__main__':main()
