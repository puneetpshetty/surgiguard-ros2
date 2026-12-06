import xml.etree.ElementTree as ET
from surgiguard.moveit_semantic import srdf
from surgiguard.modular_twin import NAMES

def test_semantics_preserve_cross_arm_collision_checks():
    urdf='<robot name="test"><link name="a_x"><collision/></link><link name="a_y"><collision/></link><link name="b_x"><collision/></link><link name="b_y"><collision/></link></robot>'
    result=ET.fromstring(srdf(urdf))
    groups={g.attrib["name"]:[j.attrib["name"] for j in g.findall("joint")] for g in result.findall("group")}
    assert groups["dual_arms"]==list(NAMES)
    assert groups["arm_a"]==list(NAMES[:8]) and groups["arm_b"]==list(NAMES[8:])
    pairs=[(x.attrib["link1"],x.attrib["link2"]) for x in result.findall("disable_collisions")]
    assert set(pairs)=={("a_x","a_y"),("b_x","b_y")}
