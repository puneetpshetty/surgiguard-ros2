"""Matched dropout fallback ablation on development fixtures, simulation only."""
import argparse
import json
from functools import partial
from pathlib import Path

import numpy as np

from surgiguard.challenge_dual import experiment, metrics, recovery_time
from surgiguard.dynamic_dual import render

MODES = ("unconditional_retreat","local_position_hold")
EARLY_MODES = ("unconditional_retreat","early_local_position_hold")
# These are development fixtures, not the registered 500 held-out scenarios.
CASES = (("unexpected_dropout",29,"hold"),("unexpected_dropout",2901,"hold"),
         ("unexpected_dropout",2902,"early_hold"),("dual_crossing",2903,"hold"))


def analyze(rows,stats,modes):
    result = metrics(rows,stats,modes)
    for i,mode in enumerate(modes):
        r,w = rows[i],stats[i]
        hit = (r[:,1]>0)|(r[:,3]>0)
        fallback = r[:,7]<0
        hold = r[:,7]==-4
        result[mode].update({
            "any_contact_samples":int(np.count_nonzero(hit)),
            "hold_samples":int(np.count_nonzero(hold)),
            "hold_contact_samples":int(np.count_nonzero(hit&hold)),
            "fallback_contact_samples":int(np.count_nonzero(hit&fallback)),
            "max_joint_reference_jump":float(np.max(np.abs(np.diff(r[:,28:42],axis=0)))) if len(r)>1 else 0.,
            "insertion_rmse_mm":float(1000*np.sqrt(np.mean((r[:,[16,23]]-r[:,[44,51]])**2))),
            "fallback_decisions":int(w[:,7].sum()),
        })
    return result


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--no-video",action="store_true")
    args=p.parse_args()
    out,media=Path("results/dropout_hold"),Path("media/dropout_hold")
    out.mkdir(parents=True,exist_ok=True)
    media.mkdir(parents=True,exist_ok=True)
    results={}
    for fixture,seed,policy in CASES:
        stats=[]
        modes=EARLY_MODES if policy=="early_hold" else MODES
        run=partial(experiment,fixture=fixture,seed=seed,stats=stats,policies=("retreat",policy))
        if seed==29 and not args.no_video:
            rows=render(media/"v0.29.1_dropout_hold.mp4",run=run,mode_labels=modes,version="v0.29.1")
        else:
            rows=run()
        key=f"{fixture}_{seed}_{policy}"
        results[key]=analyze(rows,stats,modes)
        for i,mode in enumerate(modes):
            np.savez_compressed(out/f"{key}_{mode}.npz",physics=rows[i],decisions=stats[i])
    payload={"scope":"synthetic local servo feedback available during high-level sensor dropout; hold is not certified stop; development fixtures only",
             "cases":results}
    (out/"summary.json").write_text(json.dumps(payload,indent=2)+"\n")
    print(json.dumps(payload))


if __name__=="__main__":
    main()
