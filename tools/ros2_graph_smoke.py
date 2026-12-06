"""Actual ROS 2 graph test, not a mocked ROS interface."""
import argparse
import json
import time
from pathlib import Path
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile,DurabilityPolicy,ReliabilityPolicy
from sensor_msgs.msg import JointState
from rosgraph_msgs.msg import Clock
from tf2_msgs.msg import TFMessage
from surgiguard.modular_twin import setup,NAMES,HOME
from scipy.spatial.transform import Rotation

def ns(stamp):return stamp.sec*1000000000+stamp.nanosec

def tfmat(t):
    a=t.transform.translation;b=t.transform.rotation
    mat=np.eye(4);mat[:3,3]=[a.x,a.y,a.z];mat[:3,:3]=Rotation.from_quat([b.x,b.y,b.z,b.w]).as_matrix()
    return mat

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True)
    p.add_argument("--model",type=Path,required=True)
    args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    rclpy.init();node=Node("surgiguard_graph_smoke")
    states={};clocks=set();dynamic={};fixed={}
    def on_state(m):
        assert tuple(m.name)==NAMES
        values=np.array([m.position,m.velocity,m.effort])
        assert values.shape==(3,16) and np.isfinite(values).all()
        states[ns(m.header.stamp)]=values
    def on_tf(m):
        for x in m.transforms:dynamic.setdefault(ns(x.header.stamp),{})[x.child_frame_id]=x
    def on_fixed(m):
        for x in m.transforms:fixed[x.child_frame_id]=x
    node.create_subscription(JointState,"/joint_states",on_state,100)
    node.create_subscription(Clock,"/clock",lambda m:clocks.add(ns(m.clock)),QoSProfile(depth=100,reliability=ReliabilityPolicy.BEST_EFFORT))
    node.create_subscription(TFMessage,"/tf",on_tf,100)
    node.create_subscription(TFMessage,"/tf_static",on_fixed,QoSProfile(depth=100,durability=DurabilityPolicy.TRANSIENT_LOCAL))
    pub=node.create_publisher(JointState,"/surgiguard/joint_command",10)
    mj,m=setup(args.model);d=mj.MjData(m)
    target=HOME.copy();target[3]=.45;target[11]=-.45
    deadline=time.monotonic()+35.;sent=False
    common=[]
    try:
        while time.monotonic()<deadline:
            rclpy.spin_once(node,timeout_sec=.05)
            if len(states)>=12 and not sent and pub.get_subscription_count():
                msg=JointState();msg.name=list(reversed(NAMES));msg.position=target[::-1].tolist()
                pub.publish(msg);sent=True
            common=sorted(set(states)&clocks&set(dynamic))
            if sent and len(common)>=100 and fixed and abs(states[max(states)][0,3]-.45)<.025:
                break
        assert sent and len(common)>=100,"insufficient clock/joint/TF matches"
        assert np.max(np.abs(states[max(states)][0,[3,11]]-target[[3,11]]))<.025,"command not tracked"
        errors=[];records=[]
        for t in common:
            q=states[t][0];d.qpos[:]=q;mj.mj_forward(m,d)
            links={"world":np.eye(4)};pending=list({**fixed,**dynamic[t]}.values())
            while pending:
                remain=[]
                for x in pending:
                    if x.header.frame_id not in links:remain.append(x);continue
                    links[x.child_frame_id]=links[x.header.frame_id]@tfmat(x)
                if len(remain)==len(pending):break
                pending=remain
            for i in range(m.nsite):
                name=mj.mj_id2name(m,mj.mjtObj.mjOBJ_SITE,i)
                assert name in links,"missing TF "+name
                errors.append(float(np.linalg.norm(links[name][:3,3]-d.site_xpos[i])))
            records.append(np.r_[t/1e9,q])
        assert max(errors)<1e-7,"ROS TF differs from native kinematics"
        np.savetxt(args.out/"ros_joint_trace.csv",records,delimiter=",",header="time_s,"+",".join(NAMES),comments="")
        result={"matched_clock_joint_tf_samples":len(common),"site_position_error_max_m":max(errors),
                "command_roll_error_rad":float(np.max(np.abs(states[max(states)][0,[3,11]]-target[[3,11]]))),
                "sim_time_span_s":(common[-1]-common[0])/1e9,"scope":"actual ROS 2 graph; simulation only"}
        (args.out/"summary.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result))
    finally:
        node.destroy_node();rclpy.shutdown()
if __name__=="__main__":main()
