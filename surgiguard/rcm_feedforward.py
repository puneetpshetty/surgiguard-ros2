"""Offline RCM tracking experiment; no hardware interfaces."""
import numpy as np
from .rcm import LOW, HIGH, RATE, tip, jacobian, reference, direction

def reference_velocity(t, kind):
    w = 2*np.pi/6
    if kind == 'circle':
        return np.array([.032*w*np.cos(w*t), -.032*w*np.sin(w*t), 0.])
    if kind == 'insertion':
        return np.array([.022*w*np.cos(w*t), .032*w*np.cos(2*w*t), .025*w*np.cos(w*t)])
    if kind == 'sweep':
        return np.array([.044*w*np.cos(w*t), .054*w*np.cos(2*w*t), 0.])
    raise ValueError(kind)

def step(q, target, velocity, dt=.01, damping=.015):
    """Exact box-constrained damped LS for this orthogonal-column Jacobian only."""
    q, target, velocity = map(lambda x: np.asarray(x, dtype=float), (q,target,velocity))
    if any(x.shape != (3,) for x in (q,target,velocity)) or not np.all(np.isfinite(np.r_[q,target,velocity,dt,damping])) or dt <= 0 or damping <= 0 or np.any(q<LOW) or np.any(q>HIGH):
        raise ValueError('invalid state or parameter')
    j = jacobian(q)
    desired = velocity + 5*(target-tip(q))
    lower = np.maximum(-RATE,(LOW-q)/dt)
    upper = np.minimum(RATE,(HIGH-q)/dt)
    # J.T J is diagonal for this particular spherical RCM parameterization.
    dq = np.clip((j.T@desired)/(np.sum(j*j,axis=0)+damping**2),lower,upper)
    nxt = np.clip(q+dt*dq,LOW,HIGH)
    return nxt,(nxt-q)/dt

def simulate(kind, dt=.01, seconds=12.):
    q=np.array([0.,0.,.10]); rows=[]
    for t in np.arange(0.,seconds,dt):
        q,dq=step(q,reference(t,kind),reference_velocity(t,kind),dt)
        target=reference(t+dt,kind); x=tip(q)
        rows.append([t+dt,*q,*dq,*target,*x,np.linalg.norm(x-target),np.linalg.norm(np.cross(x,direction(q)))])
    return np.array(rows)
