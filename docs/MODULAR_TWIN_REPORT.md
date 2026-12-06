# Modular surgical robot twin — v0.31.0

Start the post-collision-research roadmap with a separate original 16-coordinate dual-arm model. Add independent distal axial roll on both tools, collar and jaw-pad collision geometry, joint friction and native actuator limits. Retain the original 14-coordinate model and every v0.30 frozen dataset unchanged; v0.30 collision acceptance does not transfer to this new model. No proprietary OEM CAD or clinical calibration.

Export URDF from compiled MJCF: native body transforms, mass and principal inertia, joint axes, limits and dynamics; capsules represented by a cylinder and two spheres. The URDF excludes moving obstacles (environment objects). It includes named trocar and jaw-tip frames. Independent URDF forward kinematics compare native site position and orientation at 128 random configurations, while a separate 4 s native nominal motion exercise drives both rolls and other joints, records 2000 physics samples, actuator effort and contacts, and renders MP4. Velocity limits in URDF are illustrative research references, not calibrated hardware specs. URDF collision exclusions and dynamics are not yet equivalent to MuJoCo; MoveIt SRDF and ROS 2 runtime integration remain pending.

Run: pip install '.[test,visual,physics,mpc]'; python -m pytest -q tests/test_modular_twin.py; MUJOCO_GL=egl python -m surgiguard.modular_twin. Output includes URDF, summary.json, motion.csv, video. Native results pending. Next: installable ROS 2 description package, robot_state_publisher and named joint/clock bridge with actual ROS 2 runtime tests, tool exchange and model validation. No real hardware.


## Verified v0.31 evidence
CI 47605005794 job 145941513982 passed native tests and motion benchmark; artifact 15969090642. 128 randomized configurations, site position max error 8.804e-17 m, rotation matrix max error 1.346e-15; zero observed contacts in 2000 nominal physics samples. Insertion RMSE 0.8964/0.8962 mm, roll RMSE 0.073386/0.073371 rad. Native video 4 seconds, 800x600, 100 H264 frames. No real-world calibration or transferred collision acceptance.
