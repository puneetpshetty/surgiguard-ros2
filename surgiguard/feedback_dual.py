"""Simulation-only feedback reference governor for the native dual fixture."""
import numpy as np
from .rcm import direction, LOW, HIGH
from .shaft import capsule_clearance

def clearance(q,gap):
    q=np.asarray(q,float).reshape(2,3)
    piv=np.array([[-gap/2,0,0],[gap/2,0,0]])
    axes=np.array([direction(x) for x in q])
    tips=piv+q[:,2,None]*axes
    starts=tips-.2*axes
    return min(capsule_clearance(starts[0],tips[0],starts[1],tips[1],.002,.002),
               capsule_clearance(tips[0],tips[0],starts[1],tips[1],.004,.002),
               capsule_clearance(starts[0],tips[0],tips[1],tips[1],.002,.004),
               np.linalg.norm(tips[0]-tips[1])-.008)

def bound(a,b,gap):
    """Midpoint Lipschitz lower bound for straight joint interpolation only."""
    a,b=np.asarray(a).reshape(2,3),np.asarray(b).reshape(2,3)
    d=np.abs(b-a)
    length=np.maximum.reduce([a[:,2],b[:,2],.2-a[:,2],.2-b[:,2]])
    return clearance((a+b)/2,gap)-.5*np.sum(d[:,2]+length*np.sum(d[:,:2],axis=1))

def govern(q,v,request,gap,margin=.006,horizon=.04):
    """Choose a reference using measured state and velocity; not a dynamics guarantee.

    Screen a constant-velocity lookahead, then a straight joint path to each
    candidate. If none passes, command neutral yaw and report unresolved.
    """
    q,v,request=[np.asarray(x,float).reshape(6) for x in (q,v,request)]
    if not np.isfinite(np.r_[q,v,request,gap,margin,horizon]).all() or gap<=0 or margin<0 or horizon<=0:
        raise ValueError("invalid governor input")
    lo,hi=np.tile(LOW,2),np.tile(HIGH,2)
    predicted=np.clip(q+horizon*v,lo,hi)
    neutral=np.clip(q,lo,hi);neutral[[0,3]]=0
    if bound(q,predicted,gap)<margin:
        return neutral, "unresolved"
    candidates=[(request,"pass")]
    for scale in (.75,.5,.25,0.):
        for i in (0,1):
            target=request.copy();target[3*i]*=scale
            candidates.append((target,"asymmetric"))
        target=request.copy();target[[0,3]]*=scale
        candidates.append((target,"symmetric"))
    feasible=[]
    for target,status in candidates:
        target=np.clip(target,lo,hi)
        # Subdivision reduces conservatism for long reference moves.
        nodes=np.linspace(predicted,target,9)
        if all(bound(a,b,gap)>=margin for a,b in zip(nodes[:-1],nodes[1:])):
            if status=="pass":return target,status
            feasible.append((np.linalg.norm(target-request),target,status))
    if feasible:
        _,target,status=min(feasible,key=lambda x:x[0])
        return target,status
    return neutral,"unresolved"
