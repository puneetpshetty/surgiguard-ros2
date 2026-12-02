"""Generate dynamic tracking evidence and render the original articulated gimbal."""
import argparse,json
from pathlib import Path
import numpy as np
from .robot_model import COLUMNS,simulate


def frames(q):
    y,p,r=q;cy,sy=np.cos(y),np.sin(y);cp,sp=np.cos(p),np.sin(p)
    ry=np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])
    rx=np.array([[1,0,0],[0,cp,sp],[0,-sp,cp]])
    return ry,ry@rx,r


def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=Path('results/robot'));p.add_argument('--media',type=Path,default=Path('media'));p.add_argument('--no-video',action='store_true');a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True);a.media.mkdir(parents=True,exist_ok=True)
    data={m:simulate(m) for m in ('pd','compensated')};summary={}
    for m,x in data.items():
        np.savetxt(a.out/f'{m}.csv',x,delimiter=',',header=COLUMNS,comments='')
        summary[m]={'samples':len(x),'tip_rmse_mm':float(1000*np.sqrt(np.mean(x[:,16]**2))),'peak_error_mm':float(1000*np.max(x[:,16])),'saturated_steps':int(x[:,18].sum()),'insertion_range_mm':[float(1000*np.min(x[:,3])),float(1000*np.max(x[:,3]))]}
    (a.out/'summary.json').write_text(json.dumps({'source':'original synthetic lumped rigid-body gimbal surrogate','dt_s':.002,'duration_s':4.,'groups':summary},indent=2)+'\n');print(json.dumps(summary,indent=2))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation,FFMpegWriter
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig,ax=plt.subplots(2,1,figsize=(9,6),layout='constrained')
    for m,x in data.items():ax[0].plot(x[:,0],x[:,16]*1000,label=m);ax[1].plot(x[:,0],x[:,9],label=m)
    ax[0].set(ylabel='Tip error (mm)',title='Torque-driven RCM surrogate: gravity compensation');ax[1].set(xlabel='Time (s)',ylabel='Insertion effort (N)');ax[0].legend();ax[1].legend();fig.savefig(a.media/'robot_tracking.png',dpi=150);plt.close(fig)
    # Draw actual articulated solid boxes with nested rotation matrices.
    fig=plt.figure(figsize=(10,7));ax=fig.add_subplot(projection='3d');ax.set_box_aspect((1,1,1.5))
    verts=np.array([[i,j,k] for i in (-1,1) for j in (-1,1) for k in (-1,1)])
    faces=[[0,1,3,2],[4,5,7,6],[0,1,5,4],[2,3,7,6],[0,2,6,4],[1,3,7,5]]
    def box(center,half,rotation,color):
        points=(verts*np.array(half)+center)@rotation.T*1000
        ax.add_collection3d(Poly3DCollection(points[faces],facecolor=color,edgecolor='#263746',linewidth=.4,alpha=.94))
    x=data['compensated'];identity=np.eye(3)
    def draw(k):
        ax.clear();q=x[k,1:4];ry,rot,r=frames(q)
        ax.set(xlim=(-85,85),ylim=(-85,85),zlim=(-120,150),xlabel='X (mm)',ylabel='Y (mm)',zlabel='Z (mm)');ax.view_init(25,-55);ax.set_box_aspect((1,1,1.5))
        box([0,0,-.066],[.057,.045,.012],identity,'#334155')
        for side in (-1,1):
            box([side*.052,0,-.025],[.006,.01,.025],identity,'#64748b')
            box([0,side*.035,0],[.04,.004,.004],ry,'#4285ae');box([side*.036,0,0],[.004,.035,.004],ry,'#4285ae')
            box([0,0,side*.02],[.02,.004,.004],rot,'#d6a840');box([side*.016,0,0],[.004,.004,.02],rot,'#d6a840')
        # Rectangular slider carriage and cylindrical shaft surface.
        box([0,0,r-.15],[.012,.012,.018],rot,'#8498a8')
        ang,z=np.meshgrid(np.linspace(0,2*np.pi,20),np.linspace(r-.20,r,3));pts=np.stack((.002*np.cos(ang),.002*np.sin(ang),z),axis=-1)@rot.T*1000
        ax.plot_surface(pts[:,:,0],pts[:,:,1],pts[:,:,2],color='#b9c4cf',shade=True)
        ax.scatter([0],[0],[0],s=65,color='orange',label='Fixed RCM');ax.scatter(*x[k,10:13]*1000,s=40,color='#0d9488',label='Instrument tip');ax.plot(*(x[:k+1,10:13].T*1000),color='#0d9488',lw=1.5);ax.plot(*(x[:,13:16].T*1000),color='#334155',ls='--',lw=1,label='Reference')
        ax.set_title(f'SurgiGuard | articulated research surrogate | {x[k,0]:.2f} s');ax.legend(loc='upper left')
    draw(650);fig.savefig(a.media/'articulated_gimbal.png',dpi=160)
    if not a.no_video:
        ani=FuncAnimation(fig,draw,frames=range(0,len(x),40),interval=80);ani.save(a.media/'articulated_gimbal.mp4',writer=FFMpegWriter(fps=12,bitrate=1800))
    plt.close(fig)
if __name__=='__main__':main()
