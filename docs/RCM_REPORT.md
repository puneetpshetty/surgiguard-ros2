# Release 0.2.0 — 3D remote-center-of-motion kinematics

## Scope
The first 3D model represents yaw, pitch and insertion around an ideal fixed trocar. It is not a calibrated commercial manipulator, full dVRK robot, rigid-body dynamic model, or safety-rated controller. The shaft line intersects the pivot by construction. Tip position is r times the unit vector (cos(pitch) sin(yaw), sin(pitch), cos(pitch) cos(yaw)). Analytic derivatives form a 3x3 Jacobian. Damped least-squares velocity tracking uses proportional position error; componentwise velocity and position bounds are imposed before integration. The model does not represent friction, backlash, tissue deformation, actuator dynamics, or full-link collision. The 3D model is independent of the planar safety benchmark; integration is pending.

## Evidence
Three scripted trajectories (circle, insertion and sweep), each 12 s at 100 Hz, produced 3,600 samples. Excluding the initial 2 s transient:
| Scenario | Tip RMSE (mm) | 95th percentile error (mm) |
|---|---:|---:|
| Circle | 6.372 | 6.380 |
| Insertion | 6.255 | 8.798 |
| Sweep | 9.396 | 13.305 |

All 43 Python tests passed locally, including ten randomized finite-difference Jacobian checks, three position/rate-limit and tracking tests and invalid target tests. The maximum pivot-line residual was below 8e-15 mm; this is floating-point error from exact parameterization, not a measured physical tolerance. Tracking error is substantial and motivates reference-velocity feedforward and more suitable trajectory control. No claim of clinical accuracy is warranted.

Run `python -m surgiguard.rcm_benchmark` after installing visual dependencies and FFmpeg. It produces results/rcm/{circle,insertion,sweep}.csv, results/rcm/summary.json, media/rcm_benchmark.png and media/rcm_insertion.mp4 (12 seconds). CSV columns: time in seconds, angular positions/rates in rad and rad/s, insertion and insertion rate in m and m/s, desired and actual tip xyz in m, Euclidean tracking error and shaft-line residual in m. The video is generated from actual simulated points, not a clinical video. The remaining artifacts are generated in CI rather than directly committed as binary files.

## Next milestones
Add feedforward and compare against the frozen proportional baseline, solve bound-constrained differential IK rather than post-clipping, add multi-link geometry and capsule distance, integrate adaptive safety, and verify an open robot model against its kinematics documentation. Preserve independent ground-truth evaluation.
