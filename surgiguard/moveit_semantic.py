"""Generate semantic planning groups matching the synthetic collision masks."""
import itertools
import xml.etree.ElementTree as ET
from surgiguard.modular_twin import NAMES,HOME

def srdf(urdf):
    model=ET.fromstring(urdf)
    root=ET.Element("robot",name=model.attrib["name"])
    for name,joints in (("arm_a",NAMES[:8]),("arm_b",NAMES[8:]),("dual_arms",NAMES)):
        group=ET.SubElement(root,"group",name=name)
        for j in joints:ET.SubElement(group,"joint",name=j)
        state=ET.SubElement(root,"group_state",name="home",group=name)
        for j in joints:ET.SubElement(state,"joint",name=j,value=str(float(HOME[NAMES.index(j)])))
    # Native model has no intra-arm collisions: contype=1,affinity=2
    # or contype=2,affinity=1. Match this explicitly, not by sampling
    # and not by declaring cross-arm links collision-free.
    for prefix in ("a_","b_"):
        links=[l.attrib["name"] for l in model.findall("link") if l.attrib["name"].startswith(prefix) and l.find("collision") is not None]
        for a,b in itertools.combinations(links,2):
            ET.SubElement(root,"disable_collisions",link1=a,link2=b,reason="SyntheticNativeMask")
    return ET.tostring(root,encoding="unicode")

def planning_limits(urdf):
    """Explicit synthetic planning limits, not measured hardware ratings."""
    import math
    model=ET.fromstring(urdf)
    joints={j.attrib["name"]:j for j in model.findall("joint") if j.attrib["type"]!="fixed"}
    if set(joints)!=set(NAMES):
        raise ValueError("unexpected planning joint set")
    limits={}
    for name in NAMES:
        j=joints[name]
        velocity=float(j.find("limit").attrib["velocity"])
        if not math.isfinite(velocity) or velocity<=0:
            raise ValueError("invalid velocity limit")
        slide=j.attrib["type"]=="prismatic"
        limits[name]={"has_velocity_limits":True,"max_velocity":min(velocity,.04 if slide else 1.0),
                      "has_acceleration_limits":True,"max_acceleration":.08 if slide else 2.0}
    return {"joint_limits":limits}
