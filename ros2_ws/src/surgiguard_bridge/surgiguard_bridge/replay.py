"""Read-only ROS 2 replay of generated simulation telemetry; no actuator output."""
import csv,gzip,json
from collections import defaultdict
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseArray,Pose
from std_msgs.msg import String
from visualization_msgs.msg import Marker,MarkerArray

class Replay(Node):
    def __init__(self):
        super().__init__('surgiguard_replay')
        for k,v in [('telemetry','results/telemetry.csv.gz'),('scenario','soft_tissue'),('mode','adaptive'),('seed',0)]:self.declare_parameter(k,v)
        get=lambda k:self.get_parameter(k).value
        grouped=defaultdict(list)
        with gzip.open(get('telemetry'),'rt') as f:
            for r in csv.DictReader(f):
                if r['scenario']==get('scenario') and r['mode']==get('mode') and int(r['seed'])==get('seed'):grouped[int(r['step'])].append(r)
        self.frames=[grouped[k] for k in sorted(grouped)]
        if not self.frames:raise ValueError('No matching episode')
        self.i=0;self.poses=self.create_publisher(PoseArray,'/surgiguard/sim/tips',10)
        self.telemetry=self.create_publisher(String,'/surgiguard/sim/telemetry',10)
        self.markers=self.create_publisher(MarkerArray,'/surgiguard/sim/markers',10)
        self.timer=self.create_timer(.025,self.tick)
    def tick(self):
        if self.i>=len(self.frames):self.timer.cancel();return
        frame=self.frames[self.i]; p=PoseArray();p.header.frame_id='world';p.header.stamp=self.get_clock().now().to_msg();m=MarkerArray()
        for r in frame:
            pose=Pose();pose.position.x=float(r['x']);pose.position.y=float(r['y']);pose.orientation.w=1.;p.poses.append(pose)
            marker=Marker();marker.header=p.header;marker.ns='sim_tip';marker.id=int(r['arm']);marker.type=Marker.SPHERE;marker.action=Marker.ADD;marker.pose=pose;marker.scale.x=marker.scale.y=marker.scale.z=.004;marker.color.r=.9 if float(r['clearance'])<0 else .1;marker.color.g=.2 if float(r['clearance'])<0 else .8;marker.color.b=.4;marker.color.a=1.;m.markers.append(marker)
        self.poses.publish(p);self.markers.publish(m);msg=String();msg.data=json.dumps(frame);self.telemetry.publish(msg);self.i+=1

def main():
    rclpy.init();node=Replay()
    try:rclpy.spin(node)
    finally:node.destroy_node();rclpy.shutdown()
