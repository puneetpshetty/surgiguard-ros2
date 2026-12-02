import numpy as np
import pytest
from surgiguard.rcm import LOW,HIGH,RATE,tip,jacobian,step,simulate,KINDS

@pytest.mark.parametrize('seed',range(10))
def test_jacobian(seed):
    q=np.random.default_rng(seed).uniform(LOW,HIGH);eps=1e-6
    fd=np.column_stack([(tip(q+eps*e)-tip(q-eps*e))/(2*eps) for e in np.eye(3)])
    np.testing.assert_allclose(jacobian(q),fd,atol=1e-8)

@pytest.mark.parametrize('kind',KINDS)
def test_motion(kind):
    r=simulate(kind)
    assert r.shape==(1200,15)
    assert np.all(r[:,1:4]>=LOW-1e-12) and np.all(r[:,1:4]<=HIGH+1e-12)
    assert np.all(np.abs(r[:,4:7])<=RATE+1e-12)
    assert np.max(r[:,-1])<1e-12
    assert np.sqrt(np.mean(r[200:,-2]**2))<.015

@pytest.mark.parametrize('target',[[np.nan,0,0],[1,2]])
def test_invalid(target):
    with pytest.raises(ValueError):step([0,0,.1],target)
