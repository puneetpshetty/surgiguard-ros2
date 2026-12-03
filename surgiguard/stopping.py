"""Conditional stopping envelope for offline dual RCM simulation."""
import numpy as np
from .feedback_dual import clearance
from .rcm import LOW,HIGH

def envelope(q,v,gap,delay=.02,decel=(4.,4.,.2),uncertainty=.001):
    """Bound clearance during reaction and independent monotone braking.

    Assumes constant velocity during delay, then at least specified braking
    magnitude without reversal. Not a measured actuator capability.
    """
    q,v=np.asarray(q,float),np.asarray(v,float)
    a=np.tile(np.asarray(decel,float),2)
    if q.shape!=(6,) or v.shape!=(6,) or a.shape!=(6,) or not np.isfinite(np.r_[q,v,a,gap,delay,uncertainty]).all() or min(a)<=0 or gap<=0 or delay<0 or uncertainty<0:
        raise ValueError("invalid stopping inputs")
    travel=np.abs(v)*delay+v*v/(2*a)
    end=q+np.sign(v)*travel
    lo,hi=np.tile(LOW,2),np.tile(HIGH,2)
    if np.any(np.minimum(q,end)<lo) or np.any(np.maximum(q,end)>hi):
        return float("-inf")
    d=travel.reshape(2,3)
    r=q.reshape(2,3)[:,2];e=end.reshape(2,3)[:,2]
    length=np.maximum.reduce([r,e,.2-r,.2-e])
    return float(clearance(q,gap)-np.sum(d[:,2]+length*np.sum(d[:,:2],axis=1))-uncertainty)
