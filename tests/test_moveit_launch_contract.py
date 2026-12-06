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
