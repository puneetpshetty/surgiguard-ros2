from pathlib import Path
import xml.etree.ElementTree as ET
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

def generate_launch_description():
    models=Path(get_package_share_directory("surgiguard_sim"))/"models"
    config=Path(get_package_share_directory("surgiguard_control"))/"config"
    root=ET.parse(models/"surgiguard_modular.urdf").getroot()
    control=ET.SubElement(root,"ros2_control",name="SurgiGuardSim",type="system")
    ET.SubElement(ET.SubElement(control,"hardware"),"plugin").text="surgiguard_control/TopicSystem"
    for joint in root.findall("joint"):
        if joint.attrib["type"]=="fixed":continue
        lim=joint.find("limit")
        j=ET.SubElement(control,"joint",name=joint.attrib["name"])
        cmd=ET.SubElement(j,"command_interface",name="position")
        for k,v in (("min","lower"),("max","upper")):
            ET.SubElement(cmd,"param",name=k).text=lim.attrib[v]
        ET.SubElement(j,"state_interface",name="position")
        ET.SubElement(j,"state_interface",name="velocity")
    desc=ParameterValue(ET.tostring(root,encoding="unicode"),value_type=str)
    return LaunchDescription([
        Node(package="surgiguard_sim",executable="sim_bridge",name="surgiguard_bridge",
             parameters=[{"mode":"command","model_path":str(models/"modular_dual.xml")}],
             remappings=[("/joint_states","/surgiguard/sim_joint_states")],output="screen"),
        Node(package="robot_state_publisher",executable="robot_state_publisher",
             parameters=[{"robot_description":desc,"use_sim_time":True}],output="screen"),
        Node(package="controller_manager",executable="ros2_control_node",
             parameters=[str(config/"controllers.yaml")],output="screen"),
        Node(package="controller_manager",executable="spawner",arguments=["joint_state_broadcaster","--controller-manager-timeout","45"],output="screen"),
        Node(package="controller_manager",executable="spawner",arguments=["surgiguard_ros2_controller","--controller-manager-timeout","45"],output="screen")
    ])
