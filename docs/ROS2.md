# ROS 2 replay adapter

The ament_python package surgiguard_bridge replays generated benchmark data, publishing /surgiguard/sim/tips (PoseArray), /surgiguard/sim/markers (MarkerArray) and /surgiguard/sim/telemetry (String JSON). It never sends robot actuator commands. It stops replay at the end of the selected episode. No TF is required if RViz fixed frame is world.

On a ROS 2 Jazzy Ubuntu environment with rclpy, geometry_msgs, visualization_msgs, std_msgs and colcon installed:

```bash
source /opt/ros/jazzy/setup.bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
ros2 run surgiguard_bridge replay --ros-args -p telemetry:="$(realpath ../results/telemetry.csv.gz)" -p scenario:=orthopedic -p mode:=adaptive -p seed:=0
```

In another sourced terminal use ros2 topic echo /surgiguard/sim/telemetry or RViz2 (MarkerArray topic above). Start subscribers before playback if you want the complete six-second episode. Syntax checked only; ROS is not installed in the execution environment and runtime functionality is unverified. Foxglove can subscribe through an appropriately configured ROS bridge, which is not included. Future work: timestamp-aligned streaming, 3D simulation and integration testing. On macOS the standalone simulator runs natively; use a supported Linux VM/container for ROS.
