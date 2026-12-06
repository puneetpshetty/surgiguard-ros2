from pathlib import Path

def test_workflow_uses_active_python_for_ros_launch():
    workflow=Path(".github/workflows/moveit.yml").read_text()
    assert "python /opt/ros/jazzy/bin/ros2 launch surgiguard_moveit" in workflow
    assert "import surgiguard, rclpy, launch_ros" in workflow
    assert "cat results/moveit/launch.log" in workflow
