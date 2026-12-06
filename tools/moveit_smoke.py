"""Native MoveIt planning and explicit execution via verified ROS action adapter."""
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
from geometry_msgs.msg import Pose
from shape_msgs.msg import SolidPrimitive
from moveit_msgs.action import ExecuteTrajectory
from controller_manager_msgs.srv import ListControllers
from rclpy.qos import qos_profile_sensor_data
from moveit_msgs.msg import CollisionObject,Constraints,JointConstraint,RobotState
from moveit_msgs.srv import ApplyPlanningScene,GetStateValidity,GetMotionPlan
from surgiguard.modular_twin import NAMES,setup,HOME
from surgiguard.trajectory_contract import validate,VELOCITY

def sphere(name,pos,radius,op=CollisionObject.ADD):
    obj=CollisionObject();obj.header.frame_id="world";obj.id=name;obj.operation=op
    if op==CollisionObject.ADD:
        p=Pose();p.position.x,p.position.y,p.position.z=map(float,pos);p.orientation.w=1.
        s=SolidPrimitive();s.type=SolidPrimitive.SPHERE;s.dimensions=[radius]
        obj.primitives=[s];obj.primitive_poses=[p]
    return obj

def active_controllers(states):
    return {"surgiguard_ros2_controller", "joint_state_broadcaster"} <= {c.name for c in states if c.state=="active"}

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--native-control",action="store_true");a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    rclpy.init();node=Node("sg_moveit_smoke");rows=[];broadcast=[]
    def on_broadcast(m):
        if set(m.name)==set(NAMES) and len(m.position)==len(NAMES) and np.isfinite(m.position).all():
            stamp=m.header.stamp.sec+m.header.stamp.nanosec*1e-9
            if stamp>0 and (not broadcast or stamp>broadcast[-1]):broadcast.append(stamp)
    if a.native_control:node.create_subscription(JointState,"/joint_states",on_broadcast,qos_profile_sensor_data)
    def on_state(m):
        if set(m.name)!=set(NAMES):return
        t=m.header.stamp.sec+m.header.stamp.nanosec*1e-9
        q=np.array([m.position[m.name.index(n)] for n in NAMES])
        if not rows or t>rows[-1][0]:rows.append([t,*q])
    node.create_subscription(JointState,"/surgiguard/sim_joint_states" if a.native_control else "/joint_states",on_state,qos_profile_sensor_data)
    apply=node.create_client(ApplyPlanningScene,"/apply_planning_scene")
    valid=node.create_client(GetStateValidity,"/check_state_validity")
    plan=node.create_client(GetMotionPlan,"/plan_kinematic_path")
    action=ActionClient(node,FollowJointTrajectory,"/surgiguard_controller/follow_joint_trajectory")
    execute=ActionClient(node,ExecuteTrajectory,"/execute_trajectory") if a.native_control else None
    native_action=ActionClient(node,FollowJointTrajectory,"/surgiguard_ros2_controller/follow_joint_trajectory") if a.native_control else None
    controllers=node.create_client(ListControllers,"/controller_manager/list_controllers") if a.native_control else None
    def wait(f,timeout=30.):
        rclpy.spin_until_future_complete(node,f,timeout_sec=timeout)
        assert f.done(),"response timeout"
        return f.result()
    def state(q):
        s=RobotState();s.joint_state.name=list(NAMES);s.joint_state.position=q.tolist();s.is_diff=False
        return s
    def scene(objects):
        req=ApplyPlanningScene.Request();req.scene.is_diff=True;req.scene.world.collision_objects=objects
        assert wait(apply.call_async(req)).success
    def check(q):
        req=GetStateValidity.Request();req.robot_state=state(q);req.group_name="dual_arms"
        return wait(valid.call_async(req))
    try:
        for client in (apply,valid,plan):assert client.wait_for_service(timeout_sec=60.), f"missing service: {client.srv_name}"
        assert (execute if a.native_control else action).wait_for_server(timeout_sec=45.)
        if a.native_control:
            assert controllers.wait_for_service(timeout_sec=60.), "controller manager unavailable"
            deadline=time.monotonic()+60.
            while True:
                states=wait(controllers.call_async(ListControllers.Request()),5.).controller
                if active_controllers(states):break
                assert time.monotonic()<deadline, "native trajectory controller or joint state broadcaster not active"
                rclpy.spin_once(node,timeout_sec=.1)
            assert native_action.wait_for_server(timeout_sec=30.), "native trajectory action unavailable"
            # Drain initial state samples before selecting the planning start.
            rows.clear();broadcast.clear()
            deadline=time.monotonic()+10.
            while len(broadcast)<3 and time.monotonic()<deadline:rclpy.spin_once(node,timeout_sec=.1)
            assert len(broadcast)>=3, "missing advancing complete joint state broadcaster samples"
        end=time.monotonic()+5.
        while not rows and time.monotonic()<end:rclpy.spin_once(node,timeout_sec=.1)
        assert rows
        start=np.array(rows[-1][1:]);mj,m=setup();d=mj.MjData(m)
        d.qpos[:]=start;d.mocap_pos[:]=[[0.,.3,.15],[0.,-.3,.15]];mj.mj_forward(m,d)
        scene([sphere("native_a",[0.,.3,.15],.012),sphere("native_b",[0.,-.3,.15],.010)])
        assert check(start).valid,"unexpected start collision"
        tip=mj.mj_name2id(m,mj.mjtObj.mjOBJ_SITE,"a_jaw_right_tip")
        scene([sphere("negative_control",d.site_xpos[tip],.02)])
        assert not check(start).valid,"collision query failed negative control"
        scene([sphere("negative_control",[0.,0.,0.],.02,CollisionObject.REMOVE)])
        assert check(start).valid
        target=HOME.copy();target[0]=-.12;target[8]=.12;target[3]=.25;target[11]=-.25
        assert check(target).valid
        req=GetMotionPlan.Request();r=req.motion_plan_request
        r.group_name="dual_arms";r.pipeline_id="ompl";r.planner_id="RRTConnectkConfigDefault"
        r.start_state=state(start);r.allowed_planning_time=5.;r.num_planning_attempts=1
        r.max_velocity_scaling_factor=.5;r.max_acceleration_scaling_factor=.5
        goal=Constraints()
        for name,q in zip(NAMES,target):
            c=JointConstraint();c.joint_name=name;c.position=float(q);c.tolerance_above=.001;c.tolerance_below=.001;c.weight=1.;goal.joint_constraints.append(c)
        r.goal_constraints=[goal]
        resp=wait(plan.call_async(req),20.).motion_plan_response
        assert resp.error_code.val==1,f"MoveIt planning failed {resp.error_code.val}"
        traj=resp.trajectory.joint_trajectory
        assert set(traj.joint_names)==set(NAMES) and len(traj.points)>=2
        path=np.array([[p.positions[traj.joint_names.index(n)] for n in NAMES] for p in traj.points])
        assert np.isfinite(path).all() and np.max(abs(path[-1]-target))<.01
        path[0]=start
        # Explicit position-only retiming for the prior verified adapter.
        # This is not MoveIt trajectory execution manager or a certified sweep.
        times=np.r_[0.,np.cumsum(np.maximum(.06,np.max(np.abs(np.diff(path,axis=0))/(.5*VELOCITY),axis=1)))]
        validated=validate(NAMES,times,path,start,m.jnt_range)
        audited=0
        for t in np.linspace(0,times[-1],max(2,int(np.ceil(times[-1]/.02))+1)):
            d.qpos[:]=validated.sample(t);mj.mj_forward(m,d);audited+=1
            assert d.ncon==0,"native sampled contact on planned path"
        g=FollowJointTrajectory.Goal();g.trajectory.joint_names=list(NAMES)
        for t,q in zip(times,path):
            w=JointTrajectoryPoint();w.positions=q.tolist();ns=round(t*1e9);w.time_from_start=Duration(sec=ns//1000000000,nanosec=ns%1000000000);g.trajectory.points.append(w)
        if a.native_control:
            # Send the audited position-only trajectory through MoveIt execution manager.
            goal=ExecuteTrajectory.Goal();goal.trajectory.joint_trajectory=g.trajectory
            handle=wait(execute.send_goal_async(goal));assert handle.accepted
            result=wait(handle.get_result_async(),70.)
            assert result.status==GoalStatus.STATUS_SUCCEEDED and result.result.error_code.val==1, result.result.error_code.val
        else:
            handle=wait(action.send_goal_async(g));assert handle.accepted
            result=wait(handle.get_result_async(),70.);assert result.status==GoalStatus.STATUS_SUCCEEDED,result.result.error_string
        end=time.monotonic()+.3
        while time.monotonic()<end:rclpy.spin_once(node,timeout_sec=.05)
        error=np.abs(np.array(rows[-1][1:])-path[-1])
        assert max(error[[2,10]])<.002 and max(np.delete(error,[2,10]))<.03
        np.savetxt(a.out/"ros_joint_trace.csv",rows,delimiter=",",header="time_s,"+",".join(NAMES),comments="")
        np.savetxt(a.out/"planned_path.csv",np.column_stack([times,path]),delimiter=",",header="time_s,"+",".join(NAMES),comments="")
        summary={"planning_success":True,"collision_negative_control_pass":True,"execution_success":True,
                 "planner":"OMPL RRTConnect","planning_time_s":resp.planning_time,"waypoints":len(path),"native_audit_samples":audited,
                 "max_angular_error_rad":float(max(np.delete(error,[2,10]))),"max_insertion_error_m":float(max(error[[2,10]])),
                 "execution_backend":"MoveIt ExecuteTrajectory -> native ros2_control" if a.native_control else "explicit adapter",
                 "scope":"position-only retimed path; sampled geometry, no clinical or full dynamic safety guarantee"}
        (a.out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n");print(json.dumps(summary))
    finally:
        if rows:np.savetxt(a.out/"ros_joint_trace.csv",rows,delimiter=",",header="time_s,"+",".join(NAMES),comments="")
        node.destroy_node();rclpy.shutdown()

if __name__=="__main__":main()
