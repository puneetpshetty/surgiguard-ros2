"""Paired native physics comparison; original baseline remains unchanged."""
import json
from pathlib import Path
import numpy as np
from .native_dual import run

def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation,FFMpegWriter
    source=Path("models/gimbal.xml").read_text()
    out=Path("results/stopping");out.mkdir(parents=True,exist_ok=True)
    media=Path("media/stopping");media.mkdir(parents=True,exist_ok=True)
    summary=[];traces={}
    for gap in (.06,.07,.08):
        for mode in ("baseline","feedback","braking"):
            x=run(source,mode,gap,audit=True)
            np.savetxt(out/f"{gap}_{mode}.csv",x,delimiter=",",header="t,clearance_m,normal_force_N,yaw_error_rad,x0,y0,z0,x1,y1,z1,stop_lower_m,invalid_envelope,status_code",comments="")
            summary.append(dict(gap_m=gap,mode=mode,samples=len(x),min_clearance_mm=float(x[:,1].min()*1000),peak_force_N=float(x[:,2].max()),contact_steps=int(np.sum(x[:,2]>1e-6)),yaw_rmse_rad=float(np.sqrt(np.mean(x[:,3]**2))),brake_steps=int(np.sum(x[:,12]==5)),unresolved_steps=int(np.sum(x[:,12]==4)),invalid_envelopes=int(np.sum(x[:,11]))))
            if gap==.07:traces[mode]=x
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary))
    fig,axes=plt.subplots(3,1,figsize=(9,8),layout="constrained")
    for mode,x in traces.items():
        for ax,j,scale in zip(axes,(1,2,3),(1000,1,1)):ax.plot(x[:,0],scale*x[:,j],label=mode)
    for ax,label in zip(axes,("Clearance mm","Normal force N","Yaw error rad")):ax.set_ylabel(label);ax.legend()
    axes[-1].set_xlabel("Time s");fig.savefig(media/"comparison.png");plt.close(fig)
    fig=plt.figure(figsize=(12,4));axes=[fig.add_subplot(131+i,projection="3d") for i in range(3)]
    lines=[]
    for ax in axes:
        ax.set(xlim=(-100,100),ylim=(-60,60),zlim=(-110,140),xlabel="X mm",ylabel="Y mm",zlabel="Z mm")
        lines.append([ax.plot([],[],[],lw=3)[0] for _ in range(2)])
    def update(k):
        for ax,ls,(mode,x) in zip(axes,lines,traces.items()):
            tips=x[k,4:10].reshape(2,3);piv=np.array([[-.035,0,0],[.035,0,0]])
            starts=tips-.2*(tips-piv)/np.linalg.norm(tips-piv,axis=1)[:,None]
            for l,s,t in zip(ls,starts,tips):l.set_data_3d(*(1000*np.array([s,t])).T)
            ax.set_title(f"{mode}: {x[k,2]:.2f} N")
    FuncAnimation(fig,update,frames=range(0,2000,40),interval=80).save(media/"comparison.mp4",writer=FFMpegWriter(fps=12))
    plt.close(fig)
if __name__=="__main__":main()
