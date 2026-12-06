from pathlib import Path
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

def generate_launch_description():
    models=Path(get_package_share_directory("surgiguard_sim"))/"models"
    return LaunchDescription([
        DeclareLaunchArgument("mode",default_value="demo"),
        Node(package="surgiguard_sim",executable="sim_bridge",name="surgiguard_bridge",
             parameters=[{"mode":LaunchConfiguration("mode"),"model_path":str(models/"modular_dual.xml")}],
             output="screen"),
        Node(package="robot_state_publisher",executable="robot_state_publisher",
             parameters=[{"robot_description":(models/"surgiguard_modular.urdf").read_text(),
                          "use_sim_time":True,"publish_frequency":100.0}],output="screen")
    ])
