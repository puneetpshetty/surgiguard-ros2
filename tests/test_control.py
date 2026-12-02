import numpy as np
import pytest
from surgiguard.control import project_velocity,barrier
from surgiguard.sim import run, metrics, MODES, Config
from surgiguard.scenarios import SCENARIOS

@pytest.mark.parametrize('d,a,b,expected', [([.1,.2],[],[],[.1,.2]),([-1,.2],[[1,0]],[0],[0,.2]),([-1,-1],[[1,0],[0,1]],[.1,.2],[.1,.2]),([2,-2],[],[],[.5,-.5])])
def test_projection(d,a,b,expected):
    u,ok=project_velocity(d,a,b,.5);assert ok;np.testing.assert_allclose(u,expected)

def test_infeasible():
    u,ok=project_velocity([0,0],[[1,0],[-1,0]],[1,1],.5);assert not ok;assert np.all(u==0)

def test_nan():
    u,ok=project_velocity([float('nan'),0],[],[],.5);assert not ok;assert np.all(u==0)

def test_barrier():
    a,b=barrier([.02,0],[0,0],.01,.002,[.003,0],10);np.testing.assert_allclose(a,[1,0]);assert b==pytest.approx(-.077)

@pytest.mark.parametrize('scenario',list(SCENARIOS))
@pytest.mark.parametrize('mode',MODES)
def test_simulation(scenario,mode):
    r=run(scenario,mode,seed=4); assert len(r)==240*len(SCENARIOS[scenario].starts)
    assert all(np.isfinite(x['x']) and np.isfinite(x['y']) for x in r)
    assert all(abs(x['vx'])<=.03500001 and abs(x['vy'])<=.03500001 for x in r)
    assert metrics(r)['violation_fraction']>=0

@pytest.mark.parametrize('scenario',list(SCENARIOS))
def test_watchdog(scenario):
    r=run(scenario,'adaptive'); stale=[x for x in r if x['age']>Config().max_age];assert stale
    assert all(x['vx']==x['vy']==0 for x in stale)

def test_reproducibility():
    assert run('soft_tissue','adaptive',9)==run('soft_tissue','adaptive',9)
