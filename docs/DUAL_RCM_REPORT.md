# v0.7.0 — Offline dual-RCM motion supervisor

Two fixed trocar pivots and ideal 3-DOF shafts share a workspace. The preexisting feedforward differential IK supplies candidate joint positions; an independent supervisor selects the first feasible common scaling factor from 1, .75, .5, .25, .125, 0. The static capsules have 2 mm radius; the illustrative clearance margin is 2 mm. No physical hardware, surgical data, or validated clinical thresholds are used.

For linear joint interpolation in normalized interval time, each moving shaft tip speed is bounded by absolute insertion change plus maximum insertion times the sum of absolute yaw and pitch changes. The pivot is fixed. Clearance is Lipschitz with constant at most the sum of both endpoint speed bounds, since each point along either shaft moves no faster than its corresponding tip. Subtracting half this constant from midpoint clearance bounds the minimum interval clearance in exact arithmetic. Floating point roundoff is not formally bounded. The current method samples five joint interpolation points for the reported dense clearance, using the same capsule geometry primitive; this is not independent physical ground truth. The analytical lower bound is also reported. An already invalid envelope is reported as unresolved rather than claiming holding is safe.

## Paired experiment
48 episodes, 8 seeds, three fixture families, two controllers, 4 seconds at 40 Hz, 7,680 rows. In crossing trials, nominal trajectories deliberately conflict; offset and parallel fixtures do not. Pivot separation and nominal yaw amplitudes are seeded. The nominal controller is unchanged. Both arms share one scaling factor; no independent rerouting is attempted.

| Family | Baseline contact episodes | Supervised contact episodes | Baseline mean RMSE mm | Supervised mean RMSE mm |
|---|---:|---:|---:|---:|
| crossing | 8/8 | 0/8 | 0.1603 | 13.5470 |
| offset | 0/8 | 0/8 | 0.1605 | 0.1605 |
| parallel | 0/8 | 0/8 | 0.0372 | 0.0372 |

Worst crossing dense clearance: -4.000 mm baseline, +2.0068 mm supervised. Minimum supervised interval lower bound +2.0008 mm. Crossing average intervention fraction 46.72%; no interventions in offset or parallel. No unresolved supervisor steps. The major limitation is lost tracking under incompatible references; stopping/scaling alone is not coordinated avoidance planning. No claim of real-world safety or collision detection rate.

Eight targeted pytest cases passed locally, including 30 randomized interval bound comparisons against 101 samples and tests for invalid rates, unresolved states, contact and nominal tracking. Local execution used the existing shaft source and reconstructed RCM mathematical functions and feedforward step for valid inputs; it was not a full repository checkout, and full remote CI is unverified. Reproduce with python -m pytest tests/test_dual_rcm.py and python -m surgiguard.dual_benchmark. Outputs: results/dual/episodes.csv, telemetry.csv, summary.json, media/dual_comparison.png, media/dual_rcm.mp4. CI regenerates all outputs. Next step: coordinated re-routing or constrained IK for independent arm commands; dynamic geometry, force and calibrated uncertainty remain pending.
