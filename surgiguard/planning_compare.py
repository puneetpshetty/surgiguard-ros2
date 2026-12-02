"""Paired synthetic ablation: identical adaptive filter, with/without planner."""
import json
from pathlib import Path
from time import perf_counter
from .sim import run,metrics
from .scenarios import SCENARIOS
from .benchmark import write_csv

def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation,FFMpegWriter
    out=Path('results/planning');out.mkdir(parents=True,exist_ok=True)
    media=Path('media');media.mkdir(exist_ok=True)
    episodes=[];telemetry=[];demo={}
    for scenario in SCENARIOS:
        for seed in range(16):
            for planning in (False,True):
                start=perf_counter()
                rows=run(scenario,'adaptive',seed,planning=planning)
                elapsed=perf_counter()-start
                label='planned' if planning else 'baseline'
                for row in rows:row['mode']=label
                episodes.append(dict(metrics(rows),wall_seconds=elapsed))
                telemetry.extend(rows)
                if scenario=='endoscopic' and seed==0:demo[label]=rows
    write_csv(out/'episodes.csv',episodes);write_csv(out/'telemetry.csv.gz',telemetry)
    summary={}
    for s in SCENARIOS:
        summary[s]={}
        for mode in ('baseline','planned'):
            r=[x for x in episodes if x['scenario']==s and x['mode']==mode]
            summary[s][mode]={k:sum(x[k] for x in r)/len(r) for k in ('completed','any_violation','min_clearance_mm','path_length_mm','infeasible_steps','wall_seconds')}
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    fig,axes=plt.subplots(1,2,figsize=(12,4),layout='constrained')
    for ax,key in zip(axes,('completed','any_violation')):
        for i,mode in enumerate(('baseline','planned')):
            ax.bar([j+.35*i for j in range(len(summary))],[summary[s][mode][key] for s in summary],width=.35,label=mode)
        ax.set_xticks([j+.175 for j in range(len(summary))],list(summary),rotation=25);ax.set_title(key);ax.legend()
    fig.savefig(media/'planning_comparison.png');plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(10,5));lines=[]
    for ax,(mode,rows) in zip(axes,demo.items()):
        ax.set(xlim=(-.08,.08),ylim=(-.08,.08),aspect='equal',title=mode)
        for o in SCENARIOS['endoscopic'].obstacles:ax.add_patch(plt.Circle(o.center,o.radius,alpha=.4))
        line,=ax.plot([],[]);lines.append((line,rows))
    def update(i):
        for line,rows in lines:line.set_data([r['x'] for r in rows[:i+1]],[r['y'] for r in rows[:i+1]])
    anim=FuncAnimation(fig,update,frames=range(0,240,2),interval=50)
    anim.save(media/'planning_comparison.mp4',writer=FFMpegWriter(fps=20));plt.close(fig)
if __name__=='__main__':main()
