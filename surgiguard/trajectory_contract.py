"""Position-only trajectory contract for the simulation bridge.

All joint names must be present exactly once. Time is relative simulation time;
linear interpolation has bounded segment speed, not acceleration/jerk.
"""
from dataclasses import dataclass
import numpy as np
from surgiguard.modular_twin import NAMES

VELOCITY=np.tile([1.,1.,.04,1.,1.,1.,1.,1.],2)
GOAL_TOL=np.tile([.03,.03,.002,.03,.03,.03,.03,.03],2)
MAX_DURATION=60.
MAX_POINTS=1000

@dataclass(frozen=True)
class Trajectory:
    times:np.ndarray
    positions:np.ndarray

    def sample(self,t):
        if not np.isfinite(t):raise ValueError("invalid trajectory time")
        t=float(np.clip(t,0.,self.times[-1]))
        return np.array([np.interp(t,self.times,self.positions[:,i]) for i in range(len(NAMES))])

def validate(names,times,positions,initial,limits):
    if len(names)!=len(NAMES) or set(names)!=set(NAMES):raise ValueError("invalid joint names")
    t=np.asarray(times,float);p=np.asarray(positions,float)
    initial=np.asarray(initial,float);limits=np.asarray(limits,float)
    if t.ndim!=1 or not 1<=len(t)<=MAX_POINTS or p.shape!=(len(t),len(NAMES)):
        raise ValueError("invalid trajectory shape")
    if initial.shape!=(len(NAMES),) or limits.shape!=(len(NAMES),2):
        raise ValueError("invalid model state")
    if not all(np.isfinite(x).all() for x in (t,p,initial,limits)):
        raise ValueError("nonfinite trajectory")
    if t[0]<0 or t[-1]<=0 or t[-1]>MAX_DURATION or np.any(np.diff(t)<=0):
        raise ValueError("invalid waypoint timing")
    p=p[:,[list(names).index(n) for n in NAMES]]
    if np.any(p<limits[:,0]) or np.any(p>limits[:,1]):raise ValueError("position outside limits")
    if t[0]==0:
        if np.any(abs(p[0]-initial)>GOAL_TOL):raise ValueError("first waypoint differs from measured position")
        p=p.copy();p[0]=initial
    else:
        t=np.r_[0.,t];p=np.vstack([initial,p])
    if np.any(np.abs(np.diff(p,axis=0)/np.diff(t)[:,None])>VELOCITY+1e-10):
        raise ValueError("segment velocity exceeds research limit")
    return Trajectory(t,p)
