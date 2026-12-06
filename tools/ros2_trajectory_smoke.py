"""ROS 2 action integration: successful execution, invalid-goal rejection, cancellation."""
import argparse
import json
import time
from pathlib import Path
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from action_msgs.msg import GoalStatus
from control_msgs.action import FollowJointTrajectory
from trajectory_msgs.msg import JointTrajectoryPoint
from builtin_interfaces.msg import Duration
from sensor_msgs.msg import JointState
from surgiguard.modular_twin import NAMES,HOME

def goal(q,seconds,names=NAMES):
    g=FollowJointTrajectory.Goal()
    g.trajectory.joint_names=list(names)
    p=JointTrajectoryPoint()
    p.positions=list(map(float,q));p.time_from_start=Duration(sec=int(seconds),nanosec=round((seconds-int(seconds))*1e9))
    g.trajectory.points=[p];return g

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    rclpy.init();node=Node("surgiguard_trajectory_smoke")
    client=ActionClient(node,FollowJointTrajectory,"/surgiguard_controller/follow_joint_trajectory")
    records=[];feedback=[]
    def state(m):
        assert tuple(m.name)==NAMES
        stamp=m.header.stamp.sec+m.header.stamp.nanosec*1e-9
        if not records or stamp>records[-1][0]:records.append([stamp,*m.position])
    def fb(m):
        x=m.feedback
        assert tuple(x.joint_names)==NAMES
        assert len(x.error.positions)==16
        feedback.append(max(abs(np.array(x.error.positions))))
    node.create_subscription(JointState,"/joint_states",state,100)
    def wait(future,timeout=20.):
        rclpy.spin_until_future_complete(node,future,timeout_sec=timeout)
        assert future.done(),"action response timeout"
        return future.result()
    def spin_for(seconds):
        end=time.monotonic()+seconds
        while time.monotonic()<end:rclpy.spin_once(node,timeout_sec=.05)
    try:
        assert client.wait_for_server(timeout_sec=20.)
        spin_for(.5);assert records
        q=HOME.copy();q[3]=.5;q[11]=-.5
        h=wait(client.send_goal_async(goal(q[::-1],2.,list(reversed(NAMES))),feedback_callback=fb))
        assert h.accepted
        result=wait(h.get_result_async())
        assert result.status==GoalStatus.STATUS_SUCCEEDED and result.result.error_code==0
        spin_for(.1)
        error=float(np.max(np.abs(np.array(records[-1][1:])[ [3,11] ]-q[[3,11]])))
        assert error<.03 and feedback
        bad=q.copy();bad[3]=8.
        invalid=wait(client.send_goal_async(goal(bad,2.)))
        assert not invalid.accepted
        q2=q.copy();q2[3]=-.5;q2[11]=.5
        h2=wait(client.send_goal_async(goal(q2,4.),feedback_callback=fb))
        assert h2.accepted
        spin_for(.6)
        concurrent=wait(client.send_goal_async(goal(q,2.)))
        assert not concurrent.accepted
        cancel=wait(h2.cancel_goal_async());assert cancel.goals_canceling
        result2=wait(h2.get_result_async())
        assert result2.status==GoalStatus.STATUS_CANCELED
        spin_for(.7)
        cancel_distance=float(np.max(np.abs(np.array(records[-1][1:])[[3,11]]-q2[[3,11]])))
        assert cancel_distance>.3
        h3=wait(client.send_goal_async(goal(q,2.),feedback_callback=fb))
        assert h3.accepted and wait(h3.get_result_async()).status==GoalStatus.STATUS_SUCCEEDED
        spin_for(.1)
        np.savetxt(args.out/"ros_joint_trace.csv",records,delimiter=",",header="time_s,"+",".join(NAMES),comments="")
        summary={"successful_goals":2,"invalid_goals_rejected":1,"concurrent_goals_rejected":1,
                 "canceled_goals":1,"recorded_samples":len(records),"feedback_samples":len(feedback),
                 "initial_goal_roll_error_rad":error,"canceled_target_distance_rad":cancel_distance,
                 "scope":"native ROS 2 action and MuJoCo simulation, position-only; no real hardware"}
        (args.out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n");print(json.dumps(summary))
    finally:
        node.destroy_node();rclpy.shutdown()
if __name__=="__main__":main()
