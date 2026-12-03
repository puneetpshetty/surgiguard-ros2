import numpy as np
import pytest
from surgiguard.stopping import envelope
from surgiguard.feedback_dual import clearance
Q=np.array([0.,0.,.105,0.,0.,.105])

def test_static():
    assert envelope(Q,np.zeros(6),.07)==pytest.approx(clearance(Q,.07)-.001)

def test_speed():
    v=np.array([.3,0,0,-.3,0,0])
    assert envelope(Q,2*v,.07)<envelope(Q,v,.07)

def test_limit():
    assert envelope(Q,np.ones(6),.07)==-np.inf

def test_invalid():
    with pytest.raises(ValueError): envelope(Q,np.zeros(6),.07,decel=(0,1,1))

def test_braking_paths():
    rng=np.random.default_rng(42)
    a=np.tile([4.,4.,.2],2)
    for _ in range(30):
        v=rng.uniform(-.3,.3,6);v[[2,5]]*=.05
        lower=envelope(Q,v,.07)
        for t in np.linspace(0,.12,31):
            b=np.minimum(max(t-.02,0),np.abs(v)/a)
            x=Q+v*min(t,.02)+np.sign(v)*(np.abs(v)*b-.5*a*b*b)
            assert lower<=clearance(x,.07)-.001+1e-12
