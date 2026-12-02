"""Simulation-only 3-DOF trocar-constrained kinematics, SI units."""
import numpy as np
LOW=np.array([-1.,-.7,.04]); HIGH=np.array([1.,.7,.16]); RATE=np.array([1.2,1.2,.045])
KINDS=('circle','insertion','sweep')
COLUMNS='t,yaw,pitch,insertion,yaw_rate,pitch_rate,insertion_rate,target_x,target_y,target_z,tip_x,tip_y,tip_z,error,rcm_error'

def direction(q):
    y,p,_=q
    return np.array([np.cos(p)*np.sin(y),np.sin(p),np.cos(p)*np.cos(y)])

def tip(q):
    return q[2]*direction(q)

def jacobian(q):
    y,p,r=q
    return np.column_stack((r*np.array([np.cos(p)*np.cos(y),0.,-np.cos(p)*np.sin(y)]),r*np.array([-np.sin(p)*np.sin(y),np.cos(p),-np.sin(p)*np.cos(y)]),direction(q)))

def step(q,target,dt=.01,damping=.015):
    q,target=np.asarray(q,dtype=float),np.asarray(target,dtype=float)
    if q.shape!=(3,) or target.shape!=(3,) or not np.all(np.isfinite(np.r_[q,target,dt,damping])) or dt<=0 or damping<=0 or np.any(q<LOW) or np.any(q>HIGH):
        raise ValueError('invalid simulation state or parameter')
    j=jacobian(q)
    vel=j.T@np.linalg.solve(j@j.T+damping**2*np.eye(3),5*(target-tip(q)))
    nxt=np.clip(q+dt*np.clip(vel,-RATE,RATE),LOW,HIGH)
    return nxt,(nxt-q)/dt

def reference(t,kind):
    w=2*np.pi/6
    if kind=='circle':return np.array([.032*np.sin(w*t),.032*np.cos(w*t),.10])
    if kind=='insertion':return np.array([.022*np.sin(w*t),.016*np.sin(2*w*t),.105+.025*np.sin(w*t)])
    if kind=='sweep':return np.array([.044*np.sin(w*t),.027*np.sin(2*w*t),.095])
    raise ValueError(kind)

def simulate(kind,dt=.01,seconds=12.):
    q=np.array([0.,0.,.10]); rows=[]
    for t in np.arange(0.,seconds,dt):
        target=reference(t+dt,kind);q,dq=step(q,target,dt);x=tip(q)
        rows.append([t+dt,*q,*dq,*target,*x,np.linalg.norm(x-target),np.linalg.norm(np.cross(x,direction(q)))])
    return np.array(rows)
