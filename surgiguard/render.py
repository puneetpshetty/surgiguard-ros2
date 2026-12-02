"""Render exact simulation traces as PNG figures and MP4 clips (ffmpeg required)."""
import argparse, csv, subprocess, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .scenarios import SCENARIOS
from .sim import run,MODES,Config

COLORS={'raw':'#e67768','fixed':'#d7ad55','adaptive':'#48c7b0'}
LABEL={'raw':'Unassisted','fixed':'Fixed margin','adaptive':'Adaptive safety'}

def font(size,bold=False):
    try:return ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf',size)
    except OSError:return ImageFont.load_default()

def frame(s, traces, k):
    im=Image.new('RGB',(1280,720),'#101a2a');d=ImageDraw.Draw(im)
    d.text((32,24),'SURGIGUARD  /  SIMULATION LAB',font=font(18,True),fill='#48c7b0')
    d.text((32,54),s.label,font=font(35,True),fill='#f0f5ff')
    d.text((32,102),'Synthetic planar tool-tip model  •  Three controllers  •  Seed 0',font=font(17),fill='#a5b7cb')
    t=(k+1)*Config().dt
    d.text((1080,58),f'{t:05.2f} s',font=font(30,True),fill='#f0f5ff')
    for i,mode in enumerate(MODES):
        x=32+i*410; y=150; w=396; h=490
        d.rounded_rectangle((x,y,x+w,y+h),radius=14,fill='#17263a',outline='#35475e',width=2)
        c=COLORS[mode];d.text((x+16,y+14),LABEL[mode],font=font(23,True),fill=c)
        cx=x+w/2;cy=y+245;scale=2450
        def pt(a,b):return (cx+a*scale,cy-b*scale)
        for q in range(-60,61,20):
            xx=pt(q/1000,0)[0]; yy=pt(0,q/1000)[1]
            d.line((xx,cy-150,xx,cy+150),fill='#263a50');d.line((cx-175,yy,cx+175,yy),fill='#263a50')
        for obs in s.obstacles:
            p,_=obs.state(t);ox,oy=pt(*p);rr=obs.radius*scale
            if mode!='raw':
                margin=Config().fixed_margin+(3*Config().sigma+.00065*t if mode=='adaptive' else 0)
                rad=(obs.radius+Config().tip_radius+margin)*scale
                d.ellipse((ox-rad,oy-rad,ox+rad,oy+rad),outline='#d7ad55',width=2)
            d.ellipse((ox-rr,oy-rr,ox+rr,oy+rr),fill='#713c4b',outline='#f19897',width=2)
        n=len(s.starts); data=traces[mode]; current=data[k*n:(k+1)*n]
        for j,g in enumerate(s.goals):
            gx,gy=pt(*g);d.ellipse((gx-7,gy-7,gx+7,gy+7),outline='#e6eef9',width=2);d.line((gx-10,gy,gx+10,gy),fill='#e6eef9');d.line((gx,gy-10,gx,gy+10),fill='#e6eef9')
            hist=[pt(r['x'],r['y']) for r in data[j:(k+1)*n:n]]
            if len(hist)>1:d.line(hist,fill=c,width=3)
            tx,ty=hist[-1];d.ellipse((tx-7,ty-7,tx+7,ty+7),fill=c,outline='#ffffff',width=2)
        cl=1000*min(r['clearance'] for r in current);ge=1000*max(r['goal_error'] for r in current)
        hit=sum(r['clearance']<0 for r in data[:(k+1)*n]);stale=any(r['age']>Config().max_age for r in current)
        d.text((x+16,y+389),f'Clearance  {cl:+.1f} mm',font=font(20,True),fill='#ff9189' if cl<0 else '#e5edf6')
        d.text((x+16,y+420),f'Goal error {ge:.1f} mm  /  hits {hit}',font=font(17),fill='#a5b7cb')
        d.text((x+16,y+448),'STALE SENSOR / HOLD' if stale and mode=='adaptive' else 'Sensor stale' if stale else 'Tracking stream active',font=font(15,True),fill='#d7ad55' if stale else '#48c7b0')
    d.text((32,663),'Pink: restricted geometry    Gold: nominal margin (illustrative)    Crosshair: goal    Trail: actual computed trajectory',font=font(17),fill='#a5b7cb')
    return im

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=Path('media'));a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    dashboard={}
    for name,s in SCENARIOS.items():
        traces={m:run(name,m,0) for m in MODES};dashboard[name]={'label':s.label,'description':s.description,'goals':s.goals,'obstacles':[o.__dict__ for o in s.obstacles],'traces':{m:[{k:r[k] for k in ('step','t','arm','x','y','clearance','age','goal_error','intervened')} for r in rows] for m,rows in traces.items()}}
        proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','20','-i','-','-an','-c:v','libx264','-preset','fast','-crf','21','-pix_fmt','yuv420p','-movflags','+faststart',str(a.out/f'{name}.mp4')],stdin=subprocess.PIPE)
        for k in range(1,240,2):proc.stdin.write(frame(s,traces,k).tobytes())
        proc.stdin.close();assert proc.wait()==0
        frame(s,traces,95).save(a.out/f'{name}_preview.png')
    Path('dashboard').mkdir(exist_ok=True)
    Path('dashboard/data.json').write_text(json.dumps(dashboard,separators=(',',':')))
    rows=list(csv.DictReader(open('results/summary.csv'))); fig,axs=plt.subplots(2,1,figsize=(12,8),layout='constrained');fig.patch.set_facecolor('#f6f8fc')
    for ax,metric,title in zip(axs,['any_violation','completed'],['Episodes with a geometric boundary violation','Episodes reaching the goal within 6 mm']):
        xx=np.arange(len(SCENARIOS));width=.24
        for i,m in enumerate(MODES):
            vals=[100*float(next(r[metric] for r in rows if r['scenario']==s and r['mode']==m)) for s in SCENARIOS]
            bars=ax.bar(xx+(i-1)*width,vals,width,label=LABEL[m],color=COLORS[m]);ax.bar_label(bars,fmt='%.0f%%',padding=2,fontsize=8)
        ax.set_ylim(0,118);ax.set_ylabel('% of episodes');ax.set_xticks(xx,['Soft tissue','Orthopedic','Endoscopic','Multi-arm','Needle path']);ax.set_title(title,loc='left',fontweight='bold');ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True);ax.spines[['top','right']].set_visible(False)
    axs[0].legend(ncol=3,loc='upper right');fig.suptitle('SurgiGuard | Paired synthetic benchmark',fontsize=17,fontweight='bold');fig.savefig(a.out/'benchmark_summary.png',dpi=160);plt.close(fig)
    fig,axs=plt.subplots(1,2,figsize=(12,4),layout='constrained');traces={m:run('orthopedic',m,0) for m in MODES}
    for m,rows in traces.items():
        axs[0].plot([r['x']*1000 for r in rows],[r['y']*1000 for r in rows],label=LABEL[m],color=COLORS[m]);axs[1].plot([r['t'] for r in rows],[r['clearance']*1000 for r in rows],label=LABEL[m],color=COLORS[m])
    for o in SCENARIOS['orthopedic'].obstacles:axs[0].add_patch(plt.Circle(np.array(o.center)*1000,o.radius*1000,color='#9f5063',alpha=.35))
    axs[0].set_aspect('equal');axs[0].set(xlabel='x (mm)',ylabel='y (mm)',title='Computed tool-tip paths');axs[1].axhline(0,color='black',ls='--');axs[1].axvspan(1.6,2.05,color='gray',alpha=.15);axs[1].set(xlabel='Time (s)',ylabel='True clearance (mm)',title='Clearance and injected dropout');axs[1].legend();fig.savefig(a.out/'orthopedic_trace.png',dpi=160);plt.close(fig)
if __name__=='__main__':main()
