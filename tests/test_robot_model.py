import numpy as np
import pytest
from surgiguard.robot_model import terms,energy,integrate,simulate,reference,command,LIMIT
from surgiguard.rcm import jacobian,tip,LOW,HIGH


def test_gravity_gradient():
    q=np.array([.3,-.2,.1]);h=1e-6
    numeric=np.array([(energy(q+h*e,np.zeros(3))-energy(q-h*e,np.zeros(3)))/(2*h) for e in np.eye(3)])
    np.testing.assert_allclose(terms(q,np.zeros(3))[2],numeric,atol=1e-9)


def test_energy_conservation():
    state=np.array([.25,.1,.14,.1,-.1,.5]);initial=energy(state[:3],state[3:])
    for _ in range(100):state=integrate(state,np.zeros(3),.0005,False)
    assert abs(energy(state[:3],state[3:])-initial)<1e-9


def test_jacobian():
    q=np.array([.4,-.3,.12]);h=1e-6
    j=np.column_stack([(tip(q+h*e)-tip(q-h*e))/(2*h) for e in np.eye(3)])
    np.testing.assert_allclose(j,jacobian(q),atol=1e-9)


def test_effort_limit():
    q,v,_=reference(0);u=command(q,np.array([20.,20.,20.]),0,'compensated');assert np.all(np.abs(u)<=LIMIT)


@pytest.mark.parametrize('mode',['pd','compensated'])
def test_simulation(mode):
    rows=simulate(mode,seconds=1.)
    assert rows.shape==(500,19) and np.all(np.isfinite(rows))
    assert np.all(rows[:,1:4]>=LOW) and np.all(rows[:,1:4]<=HIGH)
    assert np.all(np.abs(rows[:,7:10])<=LIMIT)


def test_compensation_improves_tracking():
    a,b=simulate('pd',seconds=1.),simulate('compensated',seconds=1.)
    assert np.mean(b[:,16]**2)<np.mean(a[:,16]**2)
