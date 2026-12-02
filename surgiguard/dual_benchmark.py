"""Generate paired synthetic dual-RCM evidence; no physical hardware."""
import argparse,csv,json
from pathlib import Path
import numpy as np
from .dual_rcm import KINDS,MODES,run,metrics,fixture,shafts

def main():
    p=argparse.ArgumentParser();p.add_argument('--seeds',type=int,default=8);p.add_argument('--out',type=Path,default=Path('results/dual'));p.add_argument('--media',type=Path,default=Path('media'));p.add_argument('--no-video',action='store_true');a=p.parse_args()
    if a.seeds<1: raise ValueError('positive seed count required')
    a.out.mkdir(parents=True,exist_ok=True);a.media.mkdir(parents=True,exist_ok=True)
    rows=[];episodes=[];traces={}
    for k in KINDS:
        for seed in range(a.seeds):
            for mode in MODES:
                r=run(k,mode,seed);rows.extend(r);episodes.append(metrics(r))
                if k=='crossing' and seed==0:traces[mode]=r
    for filename,data in [('episodes.csv',episodes),('telemetry.csv',rows)]:
        with (a.out/filename).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    groups=[]
    for k in KINDS:
        for m in MODES:
            g=[r for r in episodes if r['kind']==k and r['mode']==m]
            groups.append(dict(kind=k,mode=m,n=len(g),contacts=sum(r['contact'] for r in g),worst_dense_mm=min(r['min_dense_mm'] for r in g),worst_lower_mm=min(r['min_lower_mm'] for r in g),mean_rmse_mm=float(np.mean([r['rmse_mm'] for r in g])),mean_intervention=float(np.mean([r['intervention_fraction'] for r in g])),unresolved=sum(r['unresolved'] for r in g)))
    summary=dict(source='synthetic dual fixed-pivot RCM kinematics',episodes=len(episodes),samples=len(rows),seeds=a.seeds,groups=groups)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation,FFMpegWriter
    fig,ax=plt.subplots(2,1,figsize=(10,6),layout='constrained')
    for m,r in traces.items():
        ax[0].plot([x['t'] for x in r],[1000*x['dense_min'] for x in r],label=m);ax[1].plot([x['t'] for x in r],[1000*x['error'] for x in r],label=m)
    ax[0].axhline(0,color='k',ls='--');ax[0].axhline(2,color='gray',ls=':');ax[0].set(ylabel='Dense sampled clearance (mm)',title='Dual RCM | Crossing fixture, seed 0');ax[1].set(xlabel='Time (s)',ylabel='Tip tracking error (mm)');ax[0].legend();ax[1].legend();fig.savefig(a.media/'dual_comparison.png',dpi=160);plt.close(fig)
    if a.no_video:return
    piv,_,_=fixture('crossing',0);fig=plt.figure(figsize=(11,5));axes=[fig.add_subplot(1,2,i+1,projection='3d') for i in range(2)];lines=[]
    for ax,m in zip(axes,MODES):
        ax.set(xlim=(-50,50),ylim=(-45,45),zlim=(0,120),xlabel='X (mm)',ylabel='Y (mm)',zlabel='Z (mm)');ax.view_init(23,-70);lines.append([ax.plot([],[],[],lw=4)[0] for _ in range(2)])
    def update(k):
        for ax,m,ls in zip(axes,MODES,lines):
            r=traces[m][k];q=np.array([[r[f'q{i}{j}'] for j in range(3)] for i in range(2)]);s=shafts(q,piv)*1000
            for i,l in enumerate(ls):l.set_data_3d(*s[2*i:2*i+2].T)
            ax.set_title(f"{m} | clearance {r['clearance']*1000:.1f} mm | scale {r['scale']:.2f}")
        fig.suptitle(f"Synthetic dual RCM | t={traces['baseline'][k]['t']:.2f} s")
    ani=FuncAnimation(fig,update,frames=range(0,len(traces['baseline']),4),interval=100);ani.save(a.media/'dual_rcm.mp4',writer=FFMpegWriter(fps=10,bitrate=1300));plt.close(fig)
if __name__=='__main__':main()
