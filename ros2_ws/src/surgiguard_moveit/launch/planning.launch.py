from pathlib import Path
import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from surgiguard.moveit_semantic import srdf, planning_limits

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
    return LaunchDescription([
        IncludeLaunchDescription(PythonLaunchDescriptionSource(str(sim/"launch/twin.launch.py")),launch_arguments={"mode":"trajectory"}.items()),
        Node(package="moveit_ros_move_group",executable="move_group",output="screen",parameters=[params])
    ])
