import numpy as np
import pytest
from surgiguard.dynamic_goal import choose_action, actions, centers_at, available, experiment, metrics, BudgetExpired
from surgiguard.goal_detour import fixture,schedule

def test_choose_first_completed_feasible():
    _,q,_,_=fixture("left_tool")
    p=np.tile(q,(2,1))
    opts=[(1,.02,p),(0,0.,p)]
    result=choose_action(opts,lambda a:np.full(9,.02),1.,clock=lambda:0.)
    assert result[0]==1 and not result[4] and result[5]==1

def test_interrupted_forecast_not_accepted():
    _,q,_,_=fixture("left_tool")
    p=np.tile(q,(2,1))
    opts=[(1,.02,p),(0,0.,p)]
    def fail(a):raise BudgetExpired
    result=choose_action(opts,fail,1.,clock=lambda:0.)
    assert result[0]==0 and result[4] and result[5]==0 and result[6]

def test_stale_actions_never_advance():
    arm,a,b,_=fixture("left_tool")
    path=np.stack([a,b]);times=schedule(path)
    lo=np.array([-1,-.7,.04,-.8,-.8,0,0]*2)
    hi=np.array([1,.7,.16,.8,.8,.65,.65]*2)
    opts=actions(path,times,0.,.02,a,arm,lo,hi,True)
    assert all(x[1]==0 for x in opts) and opts[-1][0]==0
    assert not available(3.2,"dropout")
    assert centers_at("left_tool",3.8)[0,2]<centers_at("left_tool",0.)[0,2]

def test_native_short_execution():
    pytest.importorskip("mujoco")
    s={};rows=experiment(duration=.08,stats=s)
    assert rows.shape==(2,40,56) and np.isfinite(rows).all()
    assert s["decisions"].shape==(4,10)
    assert metrics(rows,s)["governed_detour"]["path_progress_fraction"]>=0
