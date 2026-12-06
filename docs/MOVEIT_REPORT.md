# MoveIt 2 native planning and execution adapter — v0.35.0

Add separate ament package and semantic generator for dual-arm/all joint planning groups. Same-arm collision exemptions match the native synthetic model's existing collision masks; no cross-arm exemptions. This is deliberately not anatomical/self-collision validation. Use installed Jazzy OMPL configuration with joint-space RRTConnect. Native ROS CI launches move_group with original compiled model URDF, tests state validity using distant native obstacle geometry plus a temporary colliding negative-control sphere (removed before execution), requests a joint-space plan to specified goal, independently samples that reference in MuJoCo, retimes it to half research velocity limits and executes via verified position-only ROS action. Preserve measured telemetry, planned path and replay. This first MoveIt increment deliberately uses v0.33 verified trajectory adapter, not the v0.34 unverified controller manager, and disables MoveIt internal trajectory execution. It is not yet MoveIt trajectory execution manager, Cartesian IK, RViz, dynamic planning scene, or a safety-certified controller. No claim that sampled path audit guarantees dynamic safety. Build/run CI pending. Next: verified native ros2_control and connect MoveIt execution manager; further tasks in POST_COLLISION_ROADMAP.md.


## v0.37.0 startup repair
Recovered original failed run 47606904598 artifact 15969885515: launch.log reports `ModuleNotFoundError: No module named 'surgiguard'` while loading the Python launch file. The system ros2 executable uses system Python, whereas the project was installed into /tmp/sgvenv. Invoke the ROS CLI script explicitly with the active virtualenv interpreter, preflight imports, print launch logs on exit, and identify missing services in assertions. Preserve the original failure. Runtime rerun pending; no claim of planning or execution success. v0.36.1 model fidelity and general regression workflows 47611350713 and 47611350696 passed.


## v0.37.1 workflow repair
Run 47616174875 failed before job creation (zero jobs, zero artifacts); general regression run 47616175933 succeeded. Inspection found an accidentally inserted path-filter list item inside the steps block, breaking YAML structure and detaching the colcon build command. Move the filter to push.paths, restore the build command to the activated shell block, and add a YAML parser regression checking job step mappings and build context. Runtime evidence remains pending; no new MP4 exists yet. Next inspect actual MoveIt service and trajectory execution results.


## v0.37.2 time parameterization repair
Run 47620863766 reached MoveGroup initialization and OMPL planning; start and negative collision checks passed before planning request. AddTimeOptimalParameterization failed because a_yaw lacked acceleration limits. Supply robot_description_planning.joint_limits for all 16 axes, using URDF velocity bounds and synthetic acceleration limits 0.08 m/s² insertion and 2 rad/s² angular. These are research parameters, not hardware ratings. General run 47620863772 failed with missing yaml (203 passed, 54 skipped, 1 failed); declare PyYAML in test extras. New runtime and video pending. Next verify time parameterization and explicit action execution, then native controller integration.


## v0.38.0 native execution manager
v0.37.2 run 47625809305 passed actual MoveIt planning, collision negative control and explicit adapter execution: 24.895159 ms planning, 11 waypoints, 35 native audit samples, 0.000990108652 rad angular and 0.00000403997309 m insertion final error. General run 47625809248 succeeded (205 passed, 54 skipped in main job). Artifact 15978200174 includes measured joint replay. This is not native MoveIt execution-manager evidence.
Add opt-in native control launch, MoveItSimpleControllerManager mapping all 16 joints to existing JTC, ExecuteTrajectory action test and independent native measured joint stream. Preserve adapter mode. Retiming remains position-only and sampled; runtime pending. Next verify controller activation, execution and measured error, then synthetic needle tasks.


## v0.38.1 controller readiness gate
Run 47630424384 failed with MoveIt error -4: action client not connected to surgiguard_ros2_controller/follow_joint_trajectory; controller spawner was still waiting while planning and execution began. General run 47630424404 passed (206 passed, 54 skipped). Failure artifact 15978724253 retained. Require controller manager service, active trajectory controller and native action discovery before selecting fresh planning state. No relaxation of tracking gates. Runtime and video pending; next verify execution then needle task.


## v0.38.2 complete joint-state readiness
Native job 146040023223: six tests passed; controller activated, OMPL planned, but ExecuteTrajectory returned -4 because MoveIt could not receive full current joint state within 1 s. Joint-state broadcaster was only loading at abort and activated afterward. Require both controllers active and three advancing complete /joint_states messages before planning; retain independent native telemetry and save it even on failure. No tolerance changes. Runtime and video pending.


## v0.38.2 verified integration closure
Native run 47641826038 succeeded: 7 dedicated tests; OMPL RRTConnect 20.90666 ms, 12 waypoints, collision negative control and ExecuteTrajectory through native ros2_control passed; 39 independent native audit samples, maximum angular error 0.00469720462987902 rad, insertion error 0.000018148227538650197 m. General run 47641826023 passed (208 passed, 54 skipped). Artifact 15984232677 contains actual telemetry and replay. Scoped integration complete; no perception plugin or general collision safety claim.
