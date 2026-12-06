# SurgiGuard | Surgical robotics safety research platform

**Release 0.36.1 — modular robot twin development, not a medical device.**

**[Collision avoidance release report](docs/COLLISION_AVOIDANCE_RELEASE.md):** 700 paired native trials completed, all registered nominal checks passed; adverse collision failures remain open. The unrestricted release is blocked. v0.29.3 fallback development passed native tests and completed four comparisons; independent 100-pair evaluation completed; adverse failures remain.

**[v0.30.0 collision avoidance research release](docs/COLLISION_V030_FINAL.md):** scoped nominal and prospective goal acceptance achieved; 780 pairs, 24/24 prospective collision-free goal-clearance and witness passes; unrestricted safety not approved. Final release CI verifies frozen evidence and regression suite.

New [modular tool model library](docs/MODEL_LIBRARY_REPORT.md) adds three synthetic tool configurations, native Jacobian, RCM, workspace and inertia verification; v0.36.0 native CI passed, v0.36.1 gate pending.

New [MoveIt 2 planning adapter](docs/MOVEIT_REPORT.md) adds semantic groups, OMPL planning, collision-query negative control and native sampled path audit with explicit ROS action execution; CI pending.

New [native ros2_control integration](docs/ROS2_CONTROL_REPORT.md) adds a C++ simulated SystemInterface, controller manager, JTC and native measured-state verification; native Jazzy CI passed, 2/2 standard JTC goals succeeded.

New [ROS 2 trajectory action](docs/ROS2_TRAJECTORY_REPORT.md) adds named position-only FollowJointTrajectory execution, feedback, cancellation and runtime tests; v0.32 graph passed actual Jazzy CI.

New [ROS 2 Jazzy simulation graph](docs/ROS2_SIM_BRIDGE_REPORT.md) adds installable description/bridge, clock, JointState and robot_state_publisher; actual ROS runtime validation pending.

New [16-axis modular robot twin](docs/MODULAR_TWIN_REPORT.md) adds distal roll, original detailed geometry and URDF parity checks; native CI pending. [Post-collision roadmap](docs/POST_COLLISION_ROADMAP.md).

New [final prospective goal witness](docs/FINAL_GOAL_VALIDATION_REPORT.md) preserves failed original witness, audits an independent retract-wait-detour path and preregisters 24 new pairs. rc6 achieved 24/24 contact-free clearance-goal successes; final prospective audit pending.

New [observation-gated departure](docs/DEPARTURE_GATE_REPORT.md) adds a task-specific staging interlock and 24 independent native comparisons; validation pending.

New [registered dynamic goal validation](docs/GOAL_VALIDATION_REPORT.md) freezes 32 fresh pairs with independently audited goal witnesses and explicit final-goal acceptance metrics; execution pending.

New [dynamic goal recovery](docs/DYNAMIC_GOAL_REPORT.md) governs time along a validated detour with delayed obstacle forecasts and explicit fallback; native validation pending.

New [goal-preserving detour planner](docs/GOAL_DETOUR_REPORT.md) uses reduced-axis A* and swept clearance checks; native paired goal-execution comparison pending.

New [risk-ranked fallback](docs/RISK_FALLBACK_REPORT.md) evaluates bounded motion alternatives under stale obstacle observations; all fallback decisions remain unresolved, native results pending.

New [independent dropout revalidation](docs/DROPOUT_REVALIDATION_REPORT.md) completed 100 fresh pairs comparing local hold with retreat; report and failure metrics verified.

New [dropout fallback ablation](docs/DROPOUT_HOLD_REPORT.md) compares original retreat to a latched local-servo position reference with explicit unresolved status; native validation pending.

New [held-out validation](docs/HELDOUT_VALIDATION_REPORT.md) completed 500 paired trials with independently audited references and aggregate evidence.

New [complex obstacle challenge](docs/CHALLENGE_DUAL_REPORT.md) adds two moving obstacles, unexpected motion, timestamped dropout and initial-overlap recovery metrics; native validation pending.

New [progress search](docs/PROGRESS_MPC_REPORT.md) compares continuous line-search reference improvement against reserve MPC under matched deadlines; native validation pending.

New [integrated imperfect-observation MPC](docs/ROBUST_MPC_REPORT.md) combines continuous reference optimization, delayed state and obstacle estimation, heuristic reserve and cooperative deadlines; native results pending.

New [continuous nonlinear reference MPC](docs/CONTINUOUS_MPC_REPORT.md) optimizes 8 continuous variables over two native forecast stages; native validation pending.

New [deadline-aware governor](docs/DEADLINE_DUAL_REPORT.md) adds cooperative interruption and a separately evaluated retreat fallback; native validation pending.

New [optimized collision forecast](docs/OPTIMIZED_DUAL_REPORT.md) vectorizes primitive geometry and prunes provably noncompetitive candidate rollouts; performance and equivalence pending native CI.

New [multi-axis reference search](docs/MULTIAXIS_DUAL_REPORT.md) adds selective insertion retraction and asymmetric yaw to target the measured moving-obstacle failure; native results pending.

New [imperfect-observation benchmark](docs/UNCERTAIN_DUAL_REPORT.md) adds delay, bounded noise, non-oracle obstacle estimation, plant mismatch and a reserve ablation; native CI pending.

New [moving obstacle avoidance](docs/DYNAMIC_DUAL_REPORT.md) adds native moving collision geometry and matched obstacle-blind versus aware predictive experiments; CI pending.

New [swept and asymmetric dual-arm governor](docs/SWEPT_DUAL_REPORT.md) adds a linear joint-interpolation bound, independent yaw candidate search, matched force pulse fixtures and wall-time profiling; native verification pending.

New [predictive dual-arm reference governor](docs/PREDICTIVE_DUAL_REPORT.md) forecasts candidate commands using native dynamics and a sampled full-link clearance margin; measured paired results verified: 912/4000 unassisted versus 0/4000 predictive contact samples, with increased yaw tracking error.

New [dual articulated contact prototype](docs/DUAL_ARTICULATED_REPORT.md) adds full cross-arm primitive collision masks, paired native motion telemetry and engine rendering; v0.17.1 adds independent full-link AABB gap telemetry; native rerun pending CI.

The [articulated wrist/gripper](docs/ARTICULATED_WRIST_REPORT.md) adds two distal wrist joints and two independently actuated jaws to an isolated gimbal model. Native push CI 47596953145 passed (43 physics tests), 2,000 motion samples and a verified native MP4.

Latest milestone: an isolated MuJoCo tip-contact experiment with force telemetry and a paired axial reference guard. See [contact report](docs/CONTACT_REPORT.md). The original 3-DOF gimbal model and native MuJoCo tests passed v0.8.0 [CI](https://github.com/puneetpshetty/surgiguard-ros2/actions/runs/46931292401); v0.9.0 contact physics CI passed. The [dual fixture](docs/NATIVE_DUAL_REPORT.md) passed native CI. The new [feedback governor](docs/FEEDBACK_DUAL_REPORT.md) passed native CI with zero observed contact-force samples across three fixtures. See [stopping report](docs/STOPPING_REPORT.md) for measured results and the new pending braking ablation. ROS 2 runtime and commercial robot geometry are not established.

The historical [braking characterization](docs/BRAKE_CALIBRATION_REPORT.md) and [braking trace audit](docs/BRAKE_AUDIT_REPORT.md) executed in CI, but the former did not apply actuator commands. Those traces are passive dynamics, not active-braking evidence. The [corrected active/passive experiment](docs/ACTIVE_BRAKING_REPORT.md) explicitly applies controls and adds coupled excitation, strict sampling and sustained settling. Push CI 47179517313 succeeded for the corrected experiment: 38 native tests, active 0/84 vs passive 81/84 envelope exceedances (synthetic configurations only).

Research question: can uncertainty-aware shared control reduce geometric boundary violations without unacceptable losses in task completion, across different robotic surgical task analogues?

This private development branch contains the core source, reproducible benchmark, tests and rendering source. The original release ZIP delivered in the project chat also contains generated MP4s, PNGs, dashboard and complete telemetry. Generated binary artifacts are not uploaded in this initial GitHub snapshot.

## Reproduce

Requires Python 3.10+, optional C++17 compiler, FFmpeg for video, and ROS 2 separately for replay.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[test,visual]'
python -m pytest -q
python -m surgiguard.benchmark --seeds 16
python -m surgiguard.render
python -m surgiguard.robot_benchmark
cmake -S cpp -B build/cpp
cmake --build build/cpp
ctest --test-dir build/cpp --output-on-failure
```

## Original release results

| Controller | Episodes with violation | Completed (within 6 mm) |
|---|---:|---:|
| Unassisted | 80/80 | 80/80 |
| Fixed margin | 34/80 | 78/80 |
| Adaptive | 0/80 | 61/80 |

240 paired synthetic episodes, 69,120 tool-tip samples. The adaptive controller reduces observed violations at the cost of completion. The scenarios are deliberately challenging, not representative of clinical surgery. Zero observed violations is not proof of safety.

## Roadmap

- 3D articulated manipulator kinematics and dynamics, remote center of motion and link-level collision geometry.
- Better state estimation and uncertainty calibration, predictive control, planner assistance and ablation experiments.
- Surgical perception, contact mechanics, force estimation, digital twin and reproducible research dataset integration.
- Verified ROS 2 runtime, independent simulated fault supervision and event replay.
- Full experimental documentation, performance profiling, videos, dashboard and traceability.

## Restrictions

Education and offline simulation only. Never connect to a surgical robot or patient-facing system. No proprietary robot interfaces, clinical validation, affiliation, certification, or proven commercial product improvements. Full platform is a research roadmap, not a finished medical system.
