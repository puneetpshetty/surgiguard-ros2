import numpy as np
import pytest
from surgiguard.rcm import LOW,HIGH,RATE,KINDS,reference,jacobian,simulate as baseline
from surgiguard.rcm_feedforward import reference_velocity,step,simulate

@pytest.mark.parametrize('kind',KINDS)
def test_derivative(kind):
    t=.83; h=1e-6
    np.testing.assert_allclose(reference_velocity(t,kind),(reference(t+h,kind)-reference(t-h,kind))/(2*h),atol=1e-9)

@pytest.mark.parametrize('kind',KINDS)
def test_tracking(kind):
    a,b=baseline(kind),simulate(kind)
    assert b.shape==a.shape
    assert np.linalg.norm(b[200:,-2]) < .1*np.linalg.norm(a[200:,-2])
    assert np.all(b[:,1:4]>=LOW-1e-12) and np.all(b[:,1:4]<=HIGH+1e-12)
    assert np.all(np.abs(b[:,4:7])<=RATE+1e-12)
    assert np.max(b[:,-1])<1e-12

def test_orthogonal_columns():
    for q in np.random.default_rng(42).uniform(LOW,HIGH,(100,3)):
        g=jacobian(q).T@jacobian(q)
        np.testing.assert_allclose(g,np.diag(np.diag(g)),atol=1e-15)

def test_limit_and_invalid():
    q,dq=step(HIGH,[1,1,1],[1,1,1])
    assert np.all(q<=HIGH) and np.all(np.abs(dq)<=RATE+1e-12)
    with pytest.raises(ValueError): step(HIGH,[0,0,0],[np.nan,0,0])
