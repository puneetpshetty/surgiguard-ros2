import numpy as np
import pytest
from surgiguard.planner import route
from surgiguard.sim import run

def test_direct():
    np.testing.assert_allclose(route([-1,0],[1,0],[],[]),[[-1,0],[1,0]])

def test_detour():
    p=route([-1,0],[1,0],[[0,0]],[.4])
    assert len(p)>2
    for a,b in zip(p,p[1:]):
        d=b-a;t=np.clip(-a@d/(d@d),0,1)
        assert np.linalg.norm(a+t*d)>=.4-1e-12

def test_blocked_endpoint():
    assert route([0,0],[1,0],[[0,0]],[.4]) is None

def test_invalid():
    with pytest.raises(ValueError):route([0,0],[1,0],[[0,0]],[-1])

def test_planning_watchdog():
    r=run('endoscopic','adaptive',planning=True)
    assert all(x['vx']==x['vy']==0 for x in r if x['age']>.1)
    assert all(np.isfinite(x['clearance']) for x in r)

def test_multiarm_unchanged():
    assert run('multi_arm','adaptive')==run('multi_arm','adaptive',planning=True)
