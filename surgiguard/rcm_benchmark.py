"""Generate 3D kinematic evidence and video from computed trajectories."""
import argparse,json
from pathlib import Path
import numpy as np
from .rcm import simulate,COLUMNS,KINDS,direction

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,default=Path('results/rcm'));parser.add_argument('--media',type=Path,default=Path('media'));parser.add_argument('--no-video',action='store_true');a=parser.parse_args()
    a.out.mkdir(parents=True,exist_ok=True);a.media.mkdir(parents=True,exist_ok=True)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation,FFMpegWriter
    metrics={};traces={k:simulate(k) for k in KINDS}
    fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained')
    for k,r in traces.items():
        np.savetxt(a.out/f'{k}.csv',r,delimiter=',',header=COLUMNS,comments='')
        err=r[200:,-2]*1000
        metrics[k]={'samples':len(r),'steady_rmse_mm':float(np.sqrt(np.mean(err**2))),'steady_p95_mm':float(np.percentile(err,95)),'max_rcm_residual_mm':float(np.max(r[:,-1])*1000)}
        axes[0].plot(r[:,0],1000*r[:,-2],label=k);axes[1].plot(r[:,10]*1000,r[:,11]*1000,label=k)
    axes[0].set(xlabel='Time (s)',ylabel='Tracking error (mm)',title='Tip tracking error');axes[1].set(xlabel='X (mm)',ylabel='Y (mm)',title='Actual tip trajectory (XY projection)',aspect='equal');axes[0].legend();axes[1].legend();fig.suptitle('SurgiGuard | 3-DOF trocar kinematic benchmark');fig.savefig(a.media/'rcm_benchmark.png',dpi=160);plt.close(fig)
    (a.out/'summary.json').write_text(json.dumps(metrics,indent=2));print(json.dumps(metrics,indent=2))
    if a.no_video:return
    r=traces['insertion'];fig=plt.figure(figsize=(9,5));ax=fig.add_subplot(projection='3d');ax.set(xlim=(-65,65),ylim=(-65,65),zlim=(-35,160),xlabel='X (mm)',ylabel='Y (mm)',zlabel='Z (mm)');ax.view_init(25,-55);ax.plot(*(r[:,7:10]*1000).T,ls='--',color='gray',label='reference');ax.scatter([0],[0],[0],s=65,label='fixed trocar');shaft,=ax.plot([],[],[],lw=4,label='instrument shaft');path,=ax.plot([],[],[],lw=2,label='actual tip trace');ax.legend(loc='upper left');title=ax.set_title('')
    def update(i):
        row=r[i];d=direction(row[1:4]);p=row[10:13]*1000;line=np.array([-30*d,p]);shaft.set_data_3d(*line.T);path.set_data_3d(*(r[:i+1,10:13]*1000).T);title.set_text(f'SurgiGuard | 3D trocar constraint | t={row[0]:.2f} s | error={row[-2]*1000:.1f} mm');return shaft,path,title
    animation=FuncAnimation(fig,update,frames=range(0,len(r),10),interval=100);animation.save(a.media/'rcm_insertion.mp4',writer=FFMpegWriter(fps=10,bitrate=1600));plt.close(fig)
if __name__=='__main__':main()
