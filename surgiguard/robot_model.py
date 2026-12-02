"""Original fixed-pivot gimbal/slider rigid-body surrogate, SI units, offline only."""
import numpy as np
from .rcm import LOW, HIGH, tip, jacobian

MASS=.12
INERTIA=np.array([.003,.002])
DAMP=np.array([.008,.008,.25])
LIMIT=np.array([.12,.12,3.])
G=9.81


def terms(q,v):
    """Diagonal mass matrix, Coriolis, gravity and viscous friction.

    Lagrangian: two constant gimbal inertias plus a translating point mass.
    This is not an identified commercial robot or the full MJCF inertial model.
    """
    q,v=np.asarray(q,float),np.asarray(v,float)
    if q.shape!=(3,) or v.shape!=(3,) or not np.all(np.isfinite([q,v])) or q[2]<=0:
        raise ValueError('invalid state')
    y,p,r=q;dy,dp,dr=v;m=MASS;c=np.cos(p);s=np.sin(p)
    a=-2*m*r*r*c*s;b=2*m*r*c*c;d=2*m*r
    mass=np.array([INERTIA[0]+m*r*r*c*c,INERTIA[1]+m*r*r,m])
    coriolis=np.array([(a*dp+b*dr)*dy,d*dr*dp-.5*a*dy*dy,-.5*(b*dy*dy+d*dp*dp)])
    gravity=m*G*jacobian(q)[2]
    return mass,coriolis,gravity,DAMP*v


def energy(q,v):
    mass,*_=terms(q,v)
    return .5*np.dot(mass,v*v)+MASS*G*tip(q)[2]


def reference(t):
    w=2*np.pi/4
    q=np.array([.24*np.sin(w*t),.16*np.sin(2*w*t),.105+.015*np.sin(w*t)])
    v=np.array([.24*w*np.cos(w*t),.32*w*np.cos(2*w*t),.015*w*np.cos(w*t)])
    a=np.array([-.24*w*w*np.sin(w*t),-.64*w*w*np.sin(2*w*t),-.015*w*w*np.sin(w*t)])
    return q,v,a


def command(q,v,t,mode):
    target,velocity,accel=reference(t)
    m,c,g,f=terms(q,v)
    desired=400*(target-q)+40*(velocity-v)
    if mode=='compensated': u=m*(desired+accel)+c+g+f
    elif mode=='pd': u=m*desired
    else: raise ValueError(mode)
    return np.clip(u,-LIMIT,LIMIT)


def derivative(state,u,friction=True):
    q,v=state[:3],state[3:];m,c,g,f=terms(q,v)
    return np.r_[v,(u-c-g-(f if friction else 0))/m]


def integrate(state,u,dt,friction=True):
    """Fixed-step RK4 with zero-order-held generalized effort."""
    if not np.isfinite(dt) or dt<=0: raise ValueError('invalid step')
    f=lambda x:derivative(x,u,friction)
    k1=f(state);k2=f(state+dt*k1/2);k3=f(state+dt*k2/2);k4=f(state+dt*k3)
    return state+dt*(k1+2*k2+2*k3+k4)/6


def simulate(mode,dt=.002,seconds=4.):
    if not np.isfinite(dt) or dt<=0 or seconds<=0 or abs(round(seconds/dt)*dt-seconds)>1e-10:raise ValueError('invalid duration')
    state=np.r_[reference(0)[0],np.zeros(3)];rows=[]
    for k in range(round(seconds/dt)):
        t=k*dt;u=command(state[:3],state[3:],t,mode);state=integrate(state,u,dt)
        q,v=state[:3],state[3:];target=reference(t+dt)[0]
        if not np.all(np.isfinite(state)) or np.any(q<LOW) or np.any(q>HIGH):raise RuntimeError('joint envelope exceeded; no simulated hard stop')
        rows.append([t+dt,*q,*v,*u,*tip(q),*tip(target),np.linalg.norm(tip(q)-tip(target)),energy(q,v),int(np.any(np.abs(u)>=LIMIT-1e-12))])
    return np.array(rows)


COLUMNS='t,yaw,pitch,insertion,yaw_rate,pitch_rate,insertion_rate,effort_yaw,effort_pitch,effort_insertion,tip_x,tip_y,tip_z,target_x,target_y,target_z,error,energy,saturated'
