"""Two-obstacle and stale-observation challenge benchmark (offline synthetic)."""
import argparse
import json
from functools import partial
from pathlib import Path
from time import perf_counter

import numpy as np
from surgiguard.dual_articulated import home, step, cross_contacts, NAMES, aabb_pair_gaps
from surgiguard.dynamic_dual import obstacle_at, obstacle_contacts, render, summarize
from surgiguard.optimized_dual import Geometry, batch_extents
from surgiguard.predictive_dual import HOME_PAIR, CONTROL_STEPS, desired_at
from surgiguard.deadline_dual import BUDGET_S, retreat_reference
from surgiguard.robust_mpc import BudgetExpired, STAGE_STEPS, SAMPLE_STEPS
from surgiguard.progress_mpc import solve_progress
from surgiguard.swept_dual import interval_bound
from surgiguard.uncertain_dual import reserve, Q_NOISE, V_NOISE, OBS_NOISE

MODEL = Path("models/challenge_dual.xml")
MODES = ("fixed_age_reserve", "stale_aware")
FIXTURES = ("dual_crossing", "unexpected_dropout", "initial_overlap")
MAX_AGE = .14
LAG = .04
NOMINAL_MARGIN = .010


def centers_at(t, fixture):
    if fixture not in FIXTURES:
        raise ValueError("unknown fixture")
    a = obstacle_at(t,"crossing")
    b = obstacle_at(t,"offset")
    if fixture == "unexpected_dropout":
        # Continuous but unannounced change in trajectory during dropout.
        pulse = max(0.,1.-abs(t-1.65)/.24)
        b[1] += .035*pulse
        b[2] += .018*pulse
    elif fixture == "initial_overlap":
        # Starts in the left shaft and moves away; not evidence of recovery
        # caused by a controller alone.
        alpha = np.clip(t/.45,0.,1.)
        a = (1-alpha)*np.array([-.09,0.,.08])+alpha*a
    return np.stack([a,b])


def available(t,fixture):
    return not (fixture=="unexpected_dropout" and (1.40<=t<1.68 or 2.15<=t<2.29))


def estimate_at(history,t,lower,upper,lag=LAG):
    """Select only delivered samples, retaining true acquisition timestamps."""
    if not history or lag<0 or not np.isfinite(t):
        raise ValueError("invalid history")
    usable = [r for r in history if r[0]<=t-lag+1e-10]
    # At startup a pre-acquired t=0 observation is explicitly supplied.
    if not usable:
        usable = [history[0]]
    stamp,q,v,p = usable[-1]
    age = max(0.,t-stamp)
    old = next((r for r in reversed(usable[:-1]) if r[0]<=stamp-.04+1e-10),None)
    pv = np.zeros_like(p) if old is None else (p-old[3])/(stamp-old[0])
    qhat = np.clip(q+age*v,lower,upper)
    phat = p+age*pv
    if not all(np.isfinite(x).all() for x in (qhat,v,phat,pv)):
        raise ValueError("nonfinite estimate")
    return qhat,v,phat,pv,age


def setup():
    import mujoco as mj
    m = mj.MjModel.from_xml_path(str(MODEL))
    if (m.nq,m.nv,m.nu,m.nmocap)!=(14,14,14,2):
        raise ValueError("invalid challenge model")
    names = [mj.mj_id2name(m,mj.mjtObj.mjOBJ_GEOM,i) or "" for i in range(m.ngeom)]
    groups = tuple([i for i,n in enumerate(names) if n.startswith(prefix+"_")] for prefix in ("a","b"))
    obstacles = np.array([names.index("obstacle_sphere"),names.index("obstacle_sphere_2")])
    if sum(map(len,groups))+len(obstacles)!=m.ngeom:
        raise ValueError("geometry partition incomplete")
    for i,g in enumerate(obstacles):
        if m.body_mocapid[m.geom_bodyid[g]]!=i:
            raise ValueError("mocap order mismatch")
    return mj,m,groups,obstacles


class MultiGeometry:
    def __init__(self,mj,m,groups,obstacles):
        self.base = Geometry(mj,m,groups,int(obstacles[0]))
        self.obs = np.asarray(obstacles,int)
        self.radii = m.geom_size[self.obs,0].copy()

    def gaps(self,d):
        b = self.base
        c = d.geom_xpos[b.ids]
        e = batch_extents(b.sizes,d.geom_xmat[b.ids].reshape(-1,3,3),b.kinds)
        inter = float(aabb_pair_gaps(c[:b.n],e[:b.n],c[b.n:],e[b.n:]).min())
        delta = np.maximum(np.abs(d.geom_xpos[self.obs,None,:]-c[None,:,:])-e[None,:,:],0.)
        obs = np.linalg.norm(delta,axis=2).min(axis=1)-self.radii
        return np.r_[inter,obs]


def forecast(mj,m,scratch,geo,estimate,plan,t,deadline,age_aware,clock=perf_counter,stage_steps=STAGE_STEPS):
    q,v,p,pv,age = estimate
    if stage_steps<SAMPLE_STEPS or stage_steps%SAMPLE_STEPS:
        raise ValueError("invalid horizon")
    if clock()>=deadline:
        raise BudgetExpired
    mj.mj_resetData(m,scratch)
    scratch.qpos[:] = q
    scratch.qvel[:] = v
    scratch.time = t
    scratch.mocap_pos[:] = p
    mj.mj_forward(m,scratch)
    prev = scratch.qpos.copy()
    g = geo.gaps(scratch)
    reserve_age = age if age_aware else min(age,LAG)
    bounds = list(g-reserve(reserve_age,0.))
    elapsed = 0.
    speed = np.linalg.norm(pv,axis=1)
    for ref in plan:
        for k in range(stage_steps):
            if clock()>=deadline:
                raise BudgetExpired
            elapsed += m.opt.timestep
            scratch.mocap_pos[:] = p+elapsed*pv
            step(mj,m,scratch,ref)
            if (k+1)%SAMPLE_STEPS==0:
                ng = geo.gaps(scratch)
                travel = np.r_[0.,speed*SAMPLE_STEPS*m.opt.timestep]
                b = np.array([interval_bound(prev,scratch.qpos,a,z) for a,z in zip(g,ng)])-travel
                bounds.extend(np.minimum(ng,b)-reserve(reserve_age,elapsed))
                prev,g = scratch.qpos.copy(),ng
    if clock()>=deadline:
        raise BudgetExpired
    return np.asarray(bounds)


def recovery_time(rows,dt,hold=.10):
    """First sustained contact-free, >=10 mm sampled clearance interval."""
    n = max(1,int(np.ceil(hold/dt)))
    good = (rows[:,1]==0)&(rows[:,3]==0)&(np.minimum(rows[:,5],rows[:,6])>=NOMINAL_MARGIN)
    run = 0
    for k,ok in enumerate(good):
        run = run+1 if ok else 0
        if run>=n:
            return float(rows[k-n+1,0])
    return None


def local_hold_reference(q,lower,upper,latched=None):
    """Latch the local servo position once, without repeated target chasing.

    Assumes independent local joint feedback remains available even when
    high-level timestamped measurements are stale. Simulation only.
    """
    q,lo,hi = map(lambda a:np.asarray(a,float),(q,lower,upper))
    if q.shape!=(14,) or lo.shape!=(14,) or hi.shape!=(14,) or not np.isfinite([q,lo,hi]).all() or np.any(lo>hi):
        raise ValueError("invalid local feedback or limits")
    if latched is None:
        return np.clip(q,lo,hi)
    latched = np.asarray(latched,float)
    if latched.shape!=(14,) or not np.isfinite(latched).all() or np.any(latched<lo) or np.any(latched>hi):
        raise ValueError("invalid latched reference")
    return latched.copy()


def experiment(fixture="unexpected_dropout",seed=28,frame=None,duration=4.,stats=None,scenario=None,policies=("fixed_age","retreat")):
    if len(policies)!=2 or any(p not in ("fixed_age","retreat","hold","early_hold","risk") for p in policies):
        raise ValueError("invalid paired fallback policies")
    mj,m,groups,obs = setup()
    _,plant,pg,po = setup()
    plant.dof_damping[:] *= 1.20 if scenario is None else scenario.damping
    plant.actuator_ctrlrange[:] *= .90 if scenario is None else scenario.actuator
    center_fn = (lambda t: centers_at(t,fixture)) if scenario is None else scenario.centers
    available_fn = (lambda t: available(t,fixture)) if scenario is None else scenario.available
    desired_fn = (lambda t: desired_at(t,"offset")) if scenario is None else scenario.desired
    lag = LAG if scenario is None else scenario.lag
    noise_factor = 1. if scenario is None else scenario.noise
    geo,plant_geo = MultiGeometry(mj,m,groups,obs),MultiGeometry(mj,plant,pg,po)
    scratch = mj.MjData(m)
    states = [home(mj,plant),home(mj,plant)]
    histories,rows,records = [[],[]],[[],[]],[[],[]]
    warm = [None,None]
    latch = [None,None]
    held = [HOME_PAIR.copy(),HOME_PAIR.copy()]
    decisions = [(0.,0.,True,0.),(0.,0.,True,0.)]
    dt = float(plant.opt.timestep)
    nsteps = round(duration/dt)
    rng = np.random.default_rng(seed)
    nq = rng.uniform(-1.,1.,(nsteps,14))*Q_NOISE*noise_factor
    nv = rng.uniform(-1.,1.,(nsteps,14))*V_NOISE*noise_factor
    np_ = rng.uniform(-OBS_NOISE,OBS_NOISE,(nsteps,2,3))*noise_factor
    for d in states:
        d.mocap_pos[:] = center_fn(0.)
        mj.mj_forward(plant,d)
    for k in range(nsteps):
        for i,d in enumerate(states):
            t = d.time
            if k==0 or available_fn(t):
                histories[i].append((t,d.qpos.copy()+nq[k],d.qvel.copy()+nv[k],d.mocap_pos.copy()+np_[k]))
            desired = desired_fn(t+dt)
            if k%CONTROL_STEPS==0:
                start = perf_counter()
                est = estimate_at(histories[i],t,m.jnt_range[:,0],m.jnt_range[:,1],lag=lag)
                policy = policies[i]
                stale = est[4]>MAX_AGE
                threshold = max(.08,lag+.025) if policy=="risk" else (.10 if policy=="early_hold" else MAX_AGE)
                fallback = policy!="fixed_age" and est[4]>threshold
                action_code = None
                deadline = start+BUDGET_S
                template = np.stack([desired,desired_fn(t+dt+STAGE_STEPS*dt)])
                # Stale-aware policy explicitly flags the unverified retreat
                # rather than trusting a stale feasibility label.
                if fallback:
                    if policy=="retreat":
                        plan = np.tile(retreat_reference(),(2,1))
                        score,unresolved,n,interrupt,retreat = -1.,True,0,False,True
                    elif policy=="risk":
                        from surgiguard.risk_fallback import action_options, rank_fallback, STAGE_STEPS as FALLBACK_STAGE
                        # Independent local servo feedback is assumed intact;
                        # obstacle positions/velocities remain stale estimates.
                        lo,hi=plant.jnt_range[:,0],plant.jnt_range[:,1]
                        local=np.clip(d.qpos,lo,hi)
                        local_est=(local,d.qvel.copy(),est[2],est[3],est[4])
                        opts=action_options(local,held[i],lo,hi)
                        plan,score,n,interrupt,action=rank_fallback(
                            opts,lambda p:forecast(mj,m,scratch,geo,local_est,p,t,deadline,True,stage_steps=FALLBACK_STAGE),deadline)
                        unresolved,retreat=True,False
                        action_code=-10.-action
                    else:
                        # Independent simulated local servo feedback; high-level
                        # sensor data remain stale. Never assert obstacle safety.
                        latch[i] = local_hold_reference(d.qpos,plant.jnt_range[:,0],plant.jnt_range[:,1],latch[i])
                        plan = np.tile(latch[i],(2,1))
                        score,unresolved,n,interrupt,retreat = -1.,True,0,False,False
                        try:
                            bounds = forecast(mj,m,scratch,geo,est,plan,t,deadline,True)
                            score,n = float(bounds.min()),1
                        except BudgetExpired:
                            interrupt = True
                    warm[i] = None
                else:
                    latch[i] = None
                    plan,score,unresolved,n,status,interrupt,retreat = solve_progress(
                        lambda p:forecast(mj,m,scratch,geo,est,p,t,deadline,policy!="fixed_age"),
                        template,warm[i],deadline)
                    warm[i] = plan.copy() if n else None
                held[i] = plan[0].copy()
                ms = (perf_counter()-start)*1000
                decisions[i] = (action_code if action_code is not None else -2. if retreat else -4. if fallback else 1.,score,unresolved,ms)
                records[i].append([t,n,float(interrupt),float(retreat),ms,est[4],float(stale),float(fallback)])
            d.mocap_pos[:] = center_fn(t+dt)
            step(mj,plant,d,held[i])
            n,f = cross_contacts(mj,plant,d,pg)
            oc = [obstacle_contacts(mj,plant,d,int(o)) for o in po]
            g = plant_geo.gaps(d)
            index,score,unresolved,ms = decisions[i]
            rows[i].append([d.time,n,f,sum(x[0] for x in oc),max(x[1] for x in oc),
                            g[0],min(g[1:]),index,score,float(unresolved),ms,
                            *d.mocap_pos[0],*desired,*held[i],*d.qpos,
                            *d.mocap_pos[1],g[1],g[2],oc[0][0],oc[1][0],float(available_fn(t))])
        if frame is not None and k%20==19:
            frame(plant,states,[r[-1] for r in rows])
    if stats is not None:
        stats.extend(np.asarray(r) for r in records)
    return np.asarray(rows)


def metrics(rows,stats,modes=MODES):
    result = summarize(rows[:,:,:56],modes)
    for i,mode in enumerate(modes):
        r,w = rows[i],stats[i]
        err = r[:,14:28]-r[:,42:56]
        close = (np.max(np.abs(err[:,[0,7]]),axis=1)<=.1)&(np.max(np.abs(err[:,[2,9]]),axis=1)<=.005)
        result[mode].update({
            "decision_p99_ms":float(np.percentile(w[:,4],99)),
            "retreat_decisions":int(w[:,3].sum()),
            "stale_decisions":int(w[:,6].sum()),
            "stale_fallback_decisions":int(w[:,7].sum()),
            "max_observation_age_ms":float(1000*w[:,5].max()),
            "obstacle_1_contact_samples":int(np.count_nonzero(r[:,61])),
            "obstacle_2_contact_samples":int(np.count_nonzero(r[:,62])),
            "tracking_tolerance_fraction":float(np.mean(close)),
            "first_sustained_clearance_s":recovery_time(r,.002),
        })
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--no-video",action="store_true")
    args = p.parse_args()
    out,media = Path("results/challenge_dual"),Path("media/challenge_dual")
    out.mkdir(parents=True,exist_ok=True)
    media.mkdir(parents=True,exist_ok=True)
    header = ["time_s","arm_contacts","arm_force_n","obstacle_contacts","obstacle_force_n","arm_gap_m","obstacle_gap_m","candidate_id","forecast_m","unresolved","decision_ms","obstacle_x","obstacle_y","obstacle_z"]+[f"{p}_{n}" for p in ("desired","applied","position") for n in NAMES]+["obstacle_2_x","obstacle_2_y","obstacle_2_z","obstacle_1_gap_m","obstacle_2_gap_m","obstacle_1_contacts","obstacle_2_contacts","measurement_available"]
    result = {}
    for i,fixture in enumerate(FIXTURES):
        stats = []
        run = partial(experiment,fixture=fixture,seed=28+i,stats=stats)
        rows = render(media/"v0.28.0_challenge_dual.mp4",run=run,mode_labels=MODES,version="v0.28") if fixture=="unexpected_dropout" and not args.no_video else run()
        result[fixture] = metrics(rows,stats)
        for j,mode in enumerate(MODES):
            np.savetxt(out/f"{fixture}_{mode}.csv",rows[j],delimiter=",",header=",".join(header),comments="")
            np.savetxt(out/f"{fixture}_{mode}_work.csv",stats[j],delimiter=",",header="time_s,completed,interrupted,retreat,decision_ms,observation_age_s,stale,stale_fallback",comments="")
    payload = {"scope":"synthetic two-obstacle, stale-observation challenge; initial overlap includes obstacle withdrawal",
               "max_age_ms":1000*MAX_AGE,"fixtures":result}
    (out/"summary.json").write_text(json.dumps(payload,indent=2)+"\n")
    print(json.dumps(payload))


if __name__=="__main__":
    main()
