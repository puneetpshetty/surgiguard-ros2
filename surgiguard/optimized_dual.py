"""Vectorized full-link clearance and exact incumbent pruning for offline research."""
import argparse
import json
from functools import partial
from pathlib import Path
from time import perf_counter

import numpy as np
from surgiguard.dynamic_dual import setup, gaps, obstacle_at, move_obstacle, obstacle_contacts, forecast, render, summarize
from surgiguard.dual_articulated import home, step, cross_contacts, NAMES
from surgiguard.multiaxis_dual import expanded_candidates
from surgiguard.predictive_dual import HOME_PAIR, MARGIN, CONTROL_STEPS, HORIZON_STEPS, PREDICT_SAMPLE_STEPS, choose_candidate, desired_at
from surgiguard.swept_dual import interval_bound

MODES = ("exhaustive", "pruned_vectorized")
THRESHOLD = MARGIN + .002


def batch_extents(sizes, rotations, kinds):
    """Kinds 0=box, 1=capsule, 2=cylinder. Shape (N,3) and (N,3,3)."""
    sizes, rotations, kinds = np.asarray(sizes,float), np.asarray(rotations,float), np.asarray(kinds)
    n = len(kinds)
    if sizes.shape != (n,3) or rotations.shape != (n,3,3) or not n:
        raise ValueError("invalid geometry shapes")
    if not np.isfinite(sizes).all() or not np.isfinite(rotations).all() or np.any(sizes<0) or not np.isin(kinds,[0,1,2]).all():
        raise ValueError("invalid geometry")
    r = np.abs(rotations)
    axis = r[:,:,2]
    out = np.einsum("nij,nj->ni",r,sizes)
    capsule = kinds==1
    cylinder = kinds==2
    out[capsule] = sizes[capsule,0,None]+sizes[capsule,1,None]*axis[capsule]
    out[cylinder] = sizes[cylinder,0,None]*np.sqrt(np.maximum(0.,1.-axis[cylinder]**2))+sizes[cylinder,1,None]*axis[cylinder]
    return out


class Geometry:
    def __init__(self,mj,m,groups,obstacle):
        self.ids = np.asarray(list(groups[0])+list(groups[1]),dtype=int)
        self.n = len(groups[0])
        self.obstacle = obstacle
        self.radius = float(m.geom_size[obstacle,0])
        self.sizes = m.geom_size[self.ids].copy()
        types = {int(mj.mjtGeom.mjGEOM_BOX):0,int(mj.mjtGeom.mjGEOM_CAPSULE):1,int(mj.mjtGeom.mjGEOM_CYLINDER):2}
        self.kinds = np.array([types[int(m.geom_type[i])] for i in self.ids])

    def gaps(self,d):
        c = d.geom_xpos[self.ids]
        e = batch_extents(self.sizes,d.geom_xmat[self.ids].reshape(-1,3,3),self.kinds)
        n = self.n
        delta = np.abs(c[:n,None,:]-c[None,n:,:])-e[:n,None,:]-e[None,n:,:]
        positive = np.maximum(delta,0.)
        sep = np.sqrt(np.sum(positive**2,axis=2))
        inter = np.where(np.any(delta>0,axis=2),sep,np.max(delta,axis=2)).min()
        obs_delta = np.maximum(np.abs(c-d.geom_xpos[self.obstacle])-e,0.)
        obs = np.sqrt(np.sum(obs_delta**2,axis=1)).min()-self.radius
        return float(inter),float(obs)


def prune_allowed(worst,incumbent,threshold=THRESHOLD):
    """Running minimum is an upper bound on the final score; preserve first tie."""
    return incumbent is not None and worst < threshold and worst <= incumbent


def fast_forecast(mj,m,live,scratch,geometry,q,fixture,incumbent=None,steps=HORIZON_STEPS):
    mj.mj_resetData(m,scratch)
    scratch.qpos[:] = live.qpos
    scratch.qvel[:] = live.qvel
    scratch.ctrl[:] = live.ctrl
    scratch.qacc_warmstart[:] = live.qacc_warmstart
    scratch.time = live.time
    move_obstacle(scratch,scratch.time,fixture)
    mj.mj_forward(m,scratch)
    prev = scratch.qpos.copy()
    inter,obs = geometry.gaps(scratch)
    worst = min(inter,obs)
    center = scratch.mocap_pos[0].copy()
    if prune_allowed(worst,incumbent):
        return worst,0,True
    for k in range(steps):
        move_obstacle(scratch,scratch.time+m.opt.timestep,fixture)
        step(mj,m,scratch,q)
        if (k+1)%PREDICT_SAMPLE_STEPS==0 or k+1==steps:
            ni,no = geometry.gaps(scratch)
            travel = float(np.linalg.norm(scratch.mocap_pos[0]-center))
            bound = min(interval_bound(prev,scratch.qpos,inter,ni),interval_bound(prev,scratch.qpos,obs,no)-travel)
            worst = min(worst,bound,ni,no)
            if prune_allowed(worst,incumbent):
                return worst,k+1,True
            prev,inter,obs = scratch.qpos.copy(),ni,no
            center = scratch.mocap_pos[0].copy()
    return worst,steps,False


def select_fast(options,evaluate,threshold=THRESHOLD):
    best = None
    total_steps,pruned,count = 0,0,0
    for index,q in options:
        score,steps,cut = evaluate(q,None if best is None else best[2])
        if not np.isfinite(score):
            raise ValueError("nonfinite score")
        total_steps += steps
        count += 1
        pruned += int(cut)
        if cut:
            if best is None or score>best[2] or score>=threshold:
                raise ValueError("invalid prune bound")
            continue
        if score>=threshold:
            return (index,q,score,False),(total_steps,pruned,count)
        if best is None or score>best[2]:
            best = (index,q,score,True)
    if best is None:
        raise ValueError("no complete prediction")
    return best,(total_steps,pruned,count)


def experiment(fixture="offset",frame=None,duration=4.,stats=None):
    mj,m,groups,obstacle = setup()
    geometry = Geometry(mj,m,groups,obstacle)
    states = [home(mj,m),home(mj,m)]
    scratch = mj.MjData(m)
    held = [HOME_PAIR.copy(),HOME_PAIR.copy()]
    rows = [[],[]]
    records = [[],[]]
    decisions = [(0.,0.,False,0.),(0.,0.,False,0.)]
    dt = float(m.opt.timestep)
    for d in states:
        move_obstacle(d,0.,fixture)
        mj.mj_forward(m,d)
    for k in range(round(duration/dt)):
        for i,d in enumerate(states):
            desired = desired_at(d.time+dt,"offset")
            if k%CONTROL_STEPS==0:
                start = perf_counter()
                opts = expanded_candidates(desired,fixture)
                if i:
                    result,work = select_fast(opts,lambda q,b:fast_forecast(mj,m,d,scratch,geometry,q,fixture,b))
                else:
                    counts = [0]
                    def evaluate():
                        for index,q in opts:
                            counts[0]+=1
                            yield index,q,forecast(mj,m,d,scratch,groups,obstacle,q,fixture,True)
                    result = choose_candidate(evaluate(),THRESHOLD)
                    work = (counts[0]*HORIZON_STEPS,0,counts[0])
                index,q,score,unresolved = result
                elapsed = 1000*(perf_counter()-start)
                decisions[i] = (index,score,unresolved,elapsed)
                held[i] = q
                records[i].append([d.time,*work,elapsed])
            move_obstacle(d,d.time+dt,fixture)
            step(mj,m,d,held[i])
            n,f = cross_contacts(mj,m,d,groups)
            on,of = obstacle_contacts(mj,m,d,obstacle)
            inter,obs = gaps(mj,m,d,groups,obstacle)
            index,score,unresolved,ms = decisions[i]
            rows[i].append([d.time,n,f,on,of,inter,obs,index,score,float(unresolved),ms,
                            *d.mocap_pos[0],*desired,*held[i],*d.qpos])
        if frame is not None and k%20==19:
            frame(m,states,[r[-1] for r in rows])
    if stats is not None:
        stats.extend(np.asarray(r) for r in records)
    return np.asarray(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--no-video",action="store_true")
    args = p.parse_args()
    out,media = Path("results/optimized_dual"),Path("media/optimized_dual")
    out.mkdir(parents=True,exist_ok=True)
    media.mkdir(parents=True,exist_ok=True)
    result = {}
    header = ["time_s","arm_contacts","arm_force_n","obstacle_contacts","obstacle_force_n","arm_gap_m","obstacle_gap_m","candidate_id","forecast_m","unresolved","decision_ms","obstacle_x","obstacle_y","obstacle_z"]+[f"{p}_{n}" for p in ("desired","applied","position") for n in NAMES]
    for fixture in ("offset","crossing"):
        stats = []
        run = partial(experiment,fixture=fixture,stats=stats)
        rows = render(media/"v0.23.0_optimized_dual.mp4",run=run,mode_labels=MODES,version="v0.23") if fixture=="offset" and not args.no_video else run()
        result[fixture] = summarize(rows,MODES)
        result[fixture]["max_abs_applied_reference_difference"] = float(np.max(np.abs(rows[0,:,28:42]-rows[1,:,28:42])))
        result[fixture]["max_abs_position_difference"] = float(np.max(np.abs(rows[0,:,42:56]-rows[1,:,42:56])))
        for i,mode in enumerate(MODES):
            w = stats[i]
            result[fixture][mode].update({"forecast_integration_steps":int(w[:,1].sum()),"pruned_candidates":int(w[:,2].sum()),"evaluated_candidates":int(w[:,3].sum())})
            np.savetxt(out/f"{fixture}_{mode}.csv",rows[i],delimiter=",",header=",".join(header),comments="")
            np.savetxt(out/f"{fixture}_{mode}_work.csv",w,delimiter=",",header="time_s,forecast_steps,pruned_candidates,evaluated_candidates,decision_ms",comments="")
    payload = {"scope":"synthetic oracle obstacle; exact incumbent pruning up to floating point differences","fixtures":result}
    (out/"summary.json").write_text(json.dumps(payload,indent=2)+"\n")
    print(json.dumps(payload))


if __name__=="__main__":
    main()
