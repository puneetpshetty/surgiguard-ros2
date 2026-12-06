from pathlib import Path
import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from surgiguard.moveit_semantic import srdf, planning_limits
from surgiguard.modular_twin import NAMES

def generate_launch_description():
    sim=Path(get_package_share_directory("surgiguard_sim"))
    urdf=(sim/"models/surgiguard_modular.urdf").read_text()
    default=Path(get_package_share_directory("moveit_configs_utils"))/"default_configs/ompl_planning.yaml"
    ompl=yaml.safe_load(default.read_text())
    ompl["planner_configs"]={"RRTConnectkConfigDefault":{"type":"geometric::RRTConnect","range":0.0}}
    for group in ("arm_a","arm_b","dual_arms"):
        ompl[group]={"planner_configs":["RRTConnectkConfigDefault"],"default_planner_config":"RRTConnectkConfigDefault","longest_valid_segment_fraction":0.005,"enforce_joint_model_state_space":True}
    params={"robot_description":ParameterValue(urdf,value_type=str),
            "robot_description_semantic":ParameterValue(srdf(urdf),value_type=str),
            "robot_description_planning":planning_limits(urdf),
            "planning_pipelines":["ompl"],"default_planning_pipeline":"ompl","ompl":ompl,
            "allow_trajectory_execution":False,"use_sim_time":True,
            "publish_robot_description_semantic":True}
    native=LaunchConfiguration("native_control")
    native_params=dict(params)
    native_params.update({"allow_trajectory_execution":True,
        "moveit_controller_manager":"moveit_simple_controller_manager/MoveItSimpleControllerManager",
        "moveit_simple_controller_manager":{"controller_names":["surgiguard_ros2_controller"],
            "surgiguard_ros2_controller":{"type":"FollowJointTrajectory","action_ns":"follow_joint_trajectory","default":True,"joints":list(NAMES)}},
        "trajectory_execution":{"allowed_execution_duration_scaling":2.0,"allowed_goal_duration_margin":2.0,"allowed_start_tolerance":0.02}})
    control=Path(get_package_share_directory("surgiguard_control"))
    return LaunchDescription([
        DeclareLaunchArgument("native_control",default_value="false"),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(str(control/"launch/control.launch.py")),condition=IfCondition(native)),
        Node(package="moveit_ros_move_group",executable="move_group",output="screen",parameters=[native_params],condition=IfCondition(native)),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(str(sim/"launch/twin.launch.py")),launch_arguments={"mode":"trajectory"}.items(),condition=UnlessCondition(native)),
        Node(package="moveit_ros_move_group",executable="move_group",output="screen",parameters=[params],condition=UnlessCondition(native))
    ])
