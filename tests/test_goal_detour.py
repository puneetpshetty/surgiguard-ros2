import numpy as np
import pytest
from surgiguard.goal_detour import fixture, edge_lower_bound, plan_grid, make_plan, schedule, reference_at, MARGIN

def test_edge_rejects_midpoint_obstacle():
    _,a,b,_=fixture("left_tool")
    def gap(q):return .005 if abs(q[0])<.05 else .1
    assert edge_lower_bound(a,b,gap,32)<MARGIN

def test_grid_finds_retraction_detour():
    arm,a,b,_=fixture("left_tool")
    def gap(q):
        return .003 if abs(q[arm])<.2 and q[arm+2]>.075 else .15
    path,meta=plan_grid(a,b,arm,gap)
    assert path is not None and meta["status"]=="path_found"
    np.testing.assert_allclose(path[[0,-1]],np.stack([a,b]))
    assert path[:,arm+2].min()<=.075
    times=schedule(path)
    np.testing.assert_allclose(reference_at(path,times,times[-1]),b)

def test_infeasible_endpoint_flag():
    arm,a,b,_=fixture("left_tool")
    path,meta=plan_grid(a,b,arm,lambda q:.001)
    assert path is None and meta["status"]=="endpoint_below_margin"

@pytest.mark.parametrize("name",["left_tool","right_tool"])
def test_native_goal_detour(name):
    pytest.importorskip("mujoco")
    path,meta=make_plan(name)
    assert meta["start_gap_mm"]>=15. and meta["goal_gap_mm"]>=15.
    assert meta["direct_bound_mm"]<15.
    assert path is not None and meta["planned_bound_mm"]>=15.
