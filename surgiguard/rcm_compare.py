"""Reproduce paired tracking evidence and render comparative simulation."""
import json
from pathlib import Path
import numpy as np
from .rcm import KINDS,COLUMNS,simulate as baseline,direction
from .rcm_feedforward import simulate

def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation,FFMpegWriter
    out=Path('results/rcm_compare'); out.mkdir(parents=True,exist_ok=True)
    media=Path('media');media.mkdir(exist_ok=True)
    fig,axes=plt.subplots(1,3,figsize=(12,4),layout='constrained')
    summary={}; traces={}
    for k,ax in zip(KINDS,axes):
        traces[k]={}
        for name,fn in [('baseline',baseline),('feedforward',simulate)]:
            r=fn(k);traces[k][name]=r
            np.savetxt(out/f'{k}_{name}.csv',r,delimiter=',',header=COLUMNS,comments='')
            summary[f'{k}_{name}']=float(1000*np.sqrt(np.mean(r[200:,-2]**2)))
            ax.plot(r[:,0],1000*r[:,-2],label=name)
        ax.set(title=k,xlabel='Time (s)',ylabel='Tip error (mm)');ax.legend()
    fig.savefig(media/'rcm_comparison.png',dpi=150);plt.close(fig)
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    fig=plt.figure(figsize=(10,5)); artists=[]
    for i,(name,r) in enumerate(traces['sweep'].items()):
        ax=fig.add_subplot(1,2,i+1,projection='3d')
        ax.set(xlim=(-65,65),ylim=(-65,65),zlim=(-35,160),xlabel='X mm',ylabel='Y mm',zlabel='Z mm',title=name)
        ax.plot(*(r[:,7:10]*1000).T,ls='--',color='gray')
        shaft,=ax.plot([],[],[],lw=3); trail,=ax.plot([],[],[])
        artists.append((r,shaft,trail))
    def update(i):
        for r,shaft,trail in artists:
            shaft.set_data_3d(*np.array([-30*direction(r[i,1:4]),1000*r[i,10:13]]).T)
            trail.set_data_3d(*(1000*r[:i+1,10:13]).T)
    anim=FuncAnimation(fig,update,frames=range(0,1200,10),interval=100)
    anim.save(media/'rcm_comparison.mp4',writer=FFMpegWriter(fps=10));plt.close(fig)
if __name__=='__main__':main()
