"""Offline dual-trocar kinematic experiment; never an actuator interface."""
from dataclasses import dataclass
import numpy as np
from .rcm import LOW, HIGH, RATE, direction, tip, jacobian
from .rcm_feedforward import step
from .shaft import capsule_clearance

RADIUS=.002
KINDS=('crossing','offset','parallel')
MODES=('baseline','supervised')
SCALES=(1.,.75,.5,.25,.125,0.)


def _state(q,pivots):
    q,pivots=np.asarray(q,float),np.asarray(pivots,float)
    if q.shape!=(2,3) or pivots.shape!=(2,3) or not np.all(np.isfinite([q,pivots])) or np.any(q<LOW) or np.any(q>HIGH):
        raise ValueError('invalid dual RCM state')
    return q,pivots


def shafts(q,pivots):
    q,pivots=_state(q,pivots)
    return np.array([p for i in range(2) for p in (pivots[i],pivots[i]+tip(q[i]))])


def clearance(q,pivots):
    return capsule_clearance(*shafts(q,pivots),RADIUS,RADIUS)


def interval_lower(q,nxt,pivots):
    """Conservative bound for linear joint interpolation, fixed pivots.

    In normalized time, each shaft endpoint speed is bounded by
    |delta insertion| + max insertion*(|delta yaw|+|delta pitch|).
    A midpoint sample plus half the sum of speed bounds bounds the interval.
    Floating point roundoff is not formally certified.
    """
    q,pivots=_state(q,pivots);nxt,_=_state(nxt,pivots)
    delta=np.abs(nxt-q)
    speed=delta[:,2]+np.maximum(q[:,2],nxt[:,2])*np.sum(delta[:,:2],axis=1)
    return clearance((q+nxt)/2,pivots)-.5*float(np.sum(speed))


@dataclass(frozen=True)
class Decision:
    state: np.ndarray
    scale: float
    lower: float
    status: str


def supervise(q,nxt,pivots,dt,margin=.002):
    q,pivots=_state(q,pivots);nxt,_=_state(nxt,pivots)
    if not np.isfinite(dt) or dt<=0 or not np.isfinite(margin) or margin<0 or np.any(np.abs(nxt-q)>RATE*dt+1e-12):
        raise ValueError('invalid timing, margin or nominal joint rate')
    for scale in SCALES:
        candidate=q+scale*(nxt-q)
        lower=interval_lower(q,candidate,pivots)
        if lower>=margin:
            return Decision(candidate,scale,lower,'hold' if scale==0 else 'scaled' if scale<1 else 'pass')
    # Current geometry may already violate the required envelope. Holding is
    # explicitly not a certified recovery and is reported as unresolved.
    return Decision(q.copy(),0.,clearance(q,pivots),'unresolved')


def fixture(kind,seed):
    if kind not in KINDS: raise ValueError(kind)
    rng=np.random.default_rng(seed); gap=rng.uniform(.052,.066)
    pivots=np.array([[-gap/2,0.,0.],[gap/2,0.,0.]])
    pitch=rng.uniform(-.025,.025)
    offset=.22 if kind=='offset' else 0.
    initial=np.array([[0.,pitch,.105],[0.,pitch+offset,.105]])
    amplitudes=np.array([rng.uniform(.45,.60),rng.uniform(.45,.60)])
    if kind=='parallel': amplitudes[:]=.12
    return pivots,initial,amplitudes


def reference(t,initial,amplitudes):
    w=np.pi/2; phase=.5*(1-np.cos(w*t)); derivative=.5*w*np.sin(w*t)
    signs=np.array([1.,-1.]);q=initial.copy();dq=np.zeros_like(q)
    q[:,0]+=signs*amplitudes*phase;dq[:,0]=signs*amplitudes*derivative
    return q,dq


def run(kind,mode,seed=0,dt=.025):
    if mode not in MODES or not np.isfinite(dt) or dt<=0 or abs(round(4/dt)*dt-4)>1e-9: raise ValueError('invalid mode or time step')
    pivots,q,amplitudes=fixture(kind,seed);initial=q.copy();rows=[]
    for k in range(round(4/dt)):
        t=k*dt;ref,dr=reference(t,initial,amplitudes)
        nxt=np.array([step(q[i],tip(ref[i]),jacobian(ref[i])@dr[i],dt)[0] for i in range(2)])
        if mode=='supervised': decision=supervise(q,nxt,pivots,dt)
        else: decision=Decision(nxt,1.,interval_lower(q,nxt,pivots),'baseline')
        # Independent dense samples of actual joint interpolation for evaluation.
        actual=min(clearance(q+s*(decision.state-q),pivots) for s in np.linspace(0,1,5))
        q=decision.state;target,_=reference(t+dt,initial,amplitudes)
        error=np.sqrt(np.mean([np.linalg.norm(tip(q[i])-tip(target[i]))**2 for i in range(2)]))
        rows.append(dict(kind=kind,mode=mode,seed=seed,t=t+dt,scale=decision.scale,status=decision.status,lower=decision.lower,dense_min=actual,clearance=clearance(q,pivots),error=error,**{f'q{i}{j}':q[i,j] for i in range(2) for j in range(3)}))
    return rows


def metrics(rows):
    return dict(kind=rows[0]['kind'],mode=rows[0]['mode'],seed=rows[0]['seed'],min_dense_mm=1000*min(r['dense_min'] for r in rows),min_lower_mm=1000*min(r['lower'] for r in rows),contact=int(any(r['dense_min']<0 for r in rows)),rmse_mm=1000*np.sqrt(np.mean([r['error']**2 for r in rows])),intervention_fraction=np.mean([r['scale']<1 for r in rows]),unresolved=sum(r['status']=='unresolved' for r in rows))
