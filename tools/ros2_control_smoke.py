"""Verify actual controller_manager, JTC action and MuJoCo measured state."""
import argparse
import json
import time
from pathlib import Path
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from rclpy.qos import qos_profile_sensor_data
from action_msgs.msg import GoalStatus
from control_msgs.action import FollowJointTrajectory
from controller_manager_msgs.srv import ListControllers
from trajectory_msgs.msg import JointTrajectoryPoint
from builtin_interfaces.msg import Duration
from sensor_msgs.msg import JointState
from surgiguard.modular_twin import NAMES,HOME

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    rclpy.init();node=Node("sg_control_smoke")
    client=ActionClient(node,FollowJointTrajectory,"/surgiguard_ros2_controller/follow_joint_trajectory")
    listing=node.create_client(ListControllers,"/controller_manager/list_controllers")
    raw=[];broad=[];feedback=[]
    def collect(m,rows):
        if set(m.name)!=set(NAMES):return
        q=np.array([m.position[m.name.index(n)] for n in NAMES])
        t=m.header.stamp.sec+m.header.stamp.nanosec*1e-9
        assert np.isfinite(q).all()
        if not rows or t>rows[-1][0]:rows.append([t,*q])
    node.create_subscription(JointState,"/surgiguard/sim_joint_states",lambda m:collect(m,raw),qos_profile_sensor_data)
    node.create_subscription(JointState,"/joint_states",lambda m:collect(m,broad),qos_profile_sensor_data)
    def wait(future,timeout=25.):
        rclpy.spin_until_future_complete(node,future,timeout_sec=timeout)
        assert future.done(),"ROS response timeout"
        return future.result()
    def spin_for(sec):
        end=time.monotonic()+sec
        while time.monotonic()<end:rclpy.spin_once(node,timeout_sec=.05)
    try:
        assert listing.wait_for_service(timeout_sec=45.)
        assert client.wait_for_server(timeout_sec=45.)
        deadline=time.monotonic()+30.
        while time.monotonic()<deadline:
            data=wait(listing.call_async(ListControllers.Request()))
            states={x.name:x.state for x in data.controller}
            if all(states.get(n)=="active" for n in ("joint_state_broadcaster","surgiguard_ros2_controller")):break
            spin_for(.2)
        assert all(states.get(n)=="active" for n in ("joint_state_broadcaster","surgiguard_ros2_controller")),states
        spin_for(.5);assert raw and broad
        errors=[]
        for roll in (.45,-.35):
            q=HOME.copy();q[3]=roll;q[11]=-roll;q[2]=.11;q[10]=.11
            g=FollowJointTrajectory.Goal();g.trajectory.joint_names=list(NAMES)
            w=JointTrajectoryPoint();w.positions=q.tolist();w.time_from_start=Duration(sec=3)
            g.trajectory.points=[w]
            h=wait(client.send_goal_async(g,feedback_callback=lambda x:feedback.append(len(x.feedback.actual.positions))))
            assert h.accepted
            result=wait(h.get_result_async())
            assert result.status==GoalStatus.STATUS_SUCCEEDED,(result.status,result.result.error_string)
            spin_for(.35)
            err=np.abs(np.array(raw[-1][1:])-q)
            assert max(err[[3,11]])<.03 and max(err[[2,10]])<.002
            errors.append({"max_roll_rad":float(max(err[[3,11]])),"max_insertion_m":float(max(err[[2,10]]))})
        assert len(raw)>=100 and len(broad)>=100 and feedback
        # Compare independent measured streams at nearest timestamp.
        r=np.asarray(raw);b=np.asarray(broad)
        errs=[];count=0
        for row in b:
            idx=int(np.argmin(abs(r[:,0]-row[0])))
            if abs(r[idx,0]-row[0])<=.04:
                errs.append(np.max(abs(r[idx,1:]-row[1:])));count+=1
        assert count>=100 and max(errs)<.06
        np.savetxt(a.out/"ros_joint_trace.csv",r,delimiter=",",header="time_s,"+",".join(NAMES),comments="")
        summary={"active_controllers":states,"successful_goals":2,"native_state_samples":len(raw),
                 "broadcaster_samples":len(broad),"feedback_samples":len(feedback),
                 "matched_measured_samples":count,"max_matched_mixed_unit_error":float(max(errs)),
                 "goal_errors":errors,"scope":"native ros2_control controller manager/JTC and topic transport to MuJoCo; not hard real-time"}
        (a.out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n");print(json.dumps(summary))
    finally:node.destroy_node();rclpy.shutdown()

if __name__=="__main__":main()
