from pathlib import Path

def test_workflow_uses_active_python_for_ros_launch():
    workflow=Path(".github/workflows/moveit.yml").read_text()
    assert "python /opt/ros/jazzy/bin/ros2 launch surgiguard_moveit" in workflow
    assert "import surgiguard, rclpy, launch_ros" in workflow
    assert "cat results/moveit/launch.log" in workflow

def test_workflow_yaml_structure():
    import yaml
    workflow=yaml.safe_load(Path(".github/workflows/moveit.yml").read_text())
    steps=workflow["jobs"]["jazzy"]["steps"]
    assert all(isinstance(step,dict) for step in steps)
    build=[step["run"] for step in steps if "colcon --log-base" in step.get("run","")]
    assert len(build)==1
    assert "source /tmp/sgvenv/bin/activate" in build[0]
    assert "python -m pytest" in build[0]
    assert "tests/test_moveit_launch_contract.py" in workflow[True if True in workflow else "on"]["push"]["paths"]


def test_native_execution_contract():
    launch=Path("ros2_ws/src/surgiguard_moveit/launch/planning.launch.py").read_text()
    smoke=Path("tools/moveit_smoke.py").read_text()
    workflow=Path(".github/workflows/moveit.yml").read_text()
    assert "MoveItSimpleControllerManager" in launch and "surgiguard_ros2_controller" in launch
    assert "ExecuteTrajectory" in smoke and "/surgiguard/sim_joint_states" in smoke
    assert "native_control:=true" in workflow and "--native-control" in workflow


def test_native_controller_readiness_contract():
    smoke=Path("tools/moveit_smoke.py").read_text()
    assert "ListControllers.Request()" in smoke
    assert 'c.state=="active"' in smoke
    assert '"joint_state_broadcaster"' in smoke
    assert "len(broadcast)>=3" in smoke
    assert "native_action.wait_for_server" in smoke
    assert smoke.index("native_action.wait_for_server") < smoke.index("execute.send_goal_async")


def test_both_native_controllers_required():
    import ast
    from types import SimpleNamespace
    tree=ast.parse(Path("tools/moveit_smoke.py").read_text())
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="active_controllers")
    ns={};exec(compile(ast.Module(body=[fn],type_ignores=[]),"<gate>","exec"),ns)
    active=ns["active_controllers"]
    j=SimpleNamespace(name="surgiguard_ros2_controller",state="active")
    b=SimpleNamespace(name="joint_state_broadcaster",state="inactive")
    assert not active([j,b]) and not active([j])
    b.state="active";assert active([j,b])
