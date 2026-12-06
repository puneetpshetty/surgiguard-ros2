"""Multi-axis constrained candidate search for moving-obstacle avoidance.

Extends the v0.20 matched native forecast experiment without replacing it.
The prescribed obstacle trajectory remains known; no perception claims.
"""
import argparse
import json
from functools import partial
from pathlib import Path

import numpy as np

from surgiguard.dynamic_dual import experiment as paired_experiment, summarize as paired_summary, render as paired_render
from surgiguard.predictive_dual import candidates, HOME_PAIR
from surgiguard.dual_articulated import NAMES

MODES = ("yaw_only", "multi_axis")
SCALES = (1., .75, .5, .25, 0.)
INSERTION_MIN = .045
# Normalize tracking cost in radians and metres separately.
YAW_NORM = .65
SLIDE_NORM = .11


def tracking_cost(q,desired):
    diff = np.asarray(q,float)-np.asarray(desired,float)
    return float(np.sum((diff[[0,7]]/YAW_NORM)**2)+np.sum((diff[[2,9]]/SLIDE_NORM)**2))


def expanded_candidates(desired,fixture="offset"):
    """Independent yaw and obstacle-side insertion choices, ordered by cost."""
    q = np.asarray(desired,float)
    if q.shape!=(14,) or not np.isfinite(q).all():
        raise ValueError("invalid reference")
    if fixture not in ("crossing","offset"):
        raise ValueError("unknown fixture")
    if np.any(q[[2,9]]<INSERTION_MIN) or np.any(q[[2,9]]>.16):
        raise ValueError("insertion outside fixture range")
    risk = 0 if fixture=="crossing" else 7
    other = 7-risk
    options = []
    # Original symmetric yaw candidates, plus selective insertion retraction.
    for scale in SCALES:
        for insertion in (1.,.6,.25,0.):
            r = q.copy()
            r[[0,7]] *= scale
            r[risk+2] = INSERTION_MIN+insertion*(q[risk+2]-INSERTION_MIN)
            options.append(r)
    # Preserve the non-threatened arm's requested yaw where possible.
    for scale in (.5,0.):
        for insertion in (.6,.25,0.):
            r = q.copy()
            r[risk] *= scale
            r[other] = q[other]
            r[risk+2] = INSERTION_MIN+insertion*(q[risk+2]-INSERTION_MIN)
            options.append(r)
    # Two deeper retreat alternatives, preserving the original nominal home.
    for scale in (0.,-.25):
        r = q.copy()
        r[[0,7]] *= scale
        r[[2,9]] = INSERTION_MIN
        options.append(r)
    options.sort(key=lambda r: tracking_cost(r,q))
    seen = set()
    index = 0
    for r in options:
        key = tuple(r)
        if key in seen:
            continue
        seen.add(key)
        yield float(index),r
        index += 1
    if tuple(HOME_PAIR) not in seen:
        yield -1.,HOME_PAIR.copy()


def experiment(fixture="offset",frame=None,duration=4.):
    return paired_experiment(fixture=fixture,frame=frame,duration=duration,
        candidate_sets=(candidates,partial(expanded_candidates,fixture=fixture)),
        aware_modes=(True,True))


def summarize(rows):
    result = paired_summary(rows,MODES)
    for mode,r in zip(MODES,np.asarray(rows)):
        err = r[:,14:28]-r[:,42:56]
        result[mode]["insertion_rmse_mm"] = float(1000*np.sqrt(np.mean(err[:,[2,9]]**2)))
        result[mode]["insertion_modified_samples"] = int(np.count_nonzero(np.any(np.abs(r[:,[16,23]]-r[:,[30,37]])>1e-6,axis=1)))
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--no-video",action="store_true")
    args = p.parse_args()
    out,media = Path("results/multiaxis_dual"),Path("media/multiaxis_dual")
    out.mkdir(parents=True,exist_ok=True)
    media.mkdir(parents=True,exist_ok=True)
    header = ["time_s","arm_contacts","arm_force_n","obstacle_contacts","obstacle_force_n","arm_gap_m","obstacle_gap_m","candidate_id","forecast_m","unresolved","decision_ms","obstacle_x","obstacle_y","obstacle_z"]+[f"{p}_{n}" for p in ("desired","applied","position") for n in NAMES]
    result = {}
    for fixture in ("offset","crossing"):
        rows = (paired_render(media/"v0.22.0_multiaxis_dual.mp4",
                run=partial(experiment,fixture=fixture),mode_labels=MODES,version="v0.22")
                if fixture=="offset" and not args.no_video else experiment(fixture))
        result[fixture] = summarize(rows)
        for mode,r in zip(MODES,rows):
            np.savetxt(out/f"{fixture}_{mode}.csv",r,delimiter=",",header=",".join(header),comments="")
    payload = {"scope":"synthetic prescribed moving obstacle, finite candidate constrained search",
               "fixtures":result}
    (out/"summary.json").write_text(json.dumps(payload,indent=2)+"\n")
    print(json.dumps(payload))


if __name__=="__main__":
    main()
