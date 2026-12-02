"""Paired Monte Carlo benchmark; saves raw per-step and episode data."""
import argparse,csv,json,gzip
from pathlib import Path
from collections import defaultdict
import numpy as np
from .sim import run,metrics,MODES,Config
from .scenarios import SCENARIOS

def write_csv(path,rows):
    opener=gzip.open if str(path).endswith('.gz') else open
    with opener(path,'wt',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    p=argparse.ArgumentParser();p.add_argument('--seeds',type=int,default=16);p.add_argument('--out',type=Path,default=Path('results'));a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True); all_rows=[]; episodes=[]
    for scenario in SCENARIOS:
        for seed in range(a.seeds):
            for mode in MODES:
                rows=run(scenario,mode,seed);episodes.append(metrics(rows));all_rows.extend(rows)
    write_csv(a.out/'episodes.csv',episodes);write_csv(a.out/'telemetry.csv.gz',all_rows)
    groups=defaultdict(list)
    for r in episodes:groups[(r['scenario'],r['mode'])].append(r)
    summary=[]
    for (s,m),v in groups.items():
        summary.append(dict(scenario=s,mode=m,n=len(v),**{k:float(np.mean([r[k] for r in v])) for k in v[0] if k not in ('scenario','mode','seed')}))
    write_csv(a.out/'summary.csv',summary)
    (a.out/'manifest.json').write_text(json.dumps({'seeds':list(range(a.seeds)),'episodes':len(episodes),'telemetry_rows':len(all_rows),'config':Config().__dict__,'source':'synthetic planar simulation; not clinical data'},indent=2))
    print(f'{len(episodes)} episodes / {len(all_rows)} telemetry samples')
if __name__=='__main__': main()
