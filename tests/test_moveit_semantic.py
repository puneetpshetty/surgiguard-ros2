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

def test_planning_limits_cover_all_axes():
    from surgiguard.moveit_semantic import planning_limits
    import pytest
    root=ET.Element("robot",name="test")
    for name in NAMES:
        slide=name.endswith("_insertion")
        j=ET.SubElement(root,"joint",name=name,type="prismatic" if slide else "revolute")
        ET.SubElement(j,"limit",velocity="0.04" if slide else "1.0")
    limits=planning_limits(ET.tostring(root))["joint_limits"]
    assert set(limits)==set(NAMES)
    for name,limit in limits.items():
        assert limit["has_acceleration_limits"] and limit["has_velocity_limits"]
        assert limit["max_acceleration"]==(.08 if name.endswith("_insertion") else 2.)
    root.remove(root[0])
    with pytest.raises(ValueError):planning_limits(ET.tostring(root))
