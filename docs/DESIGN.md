# System design and staged development

## Architecture

The core is deliberately independent of ROS: Python simulation, a C++17 safety-filter reference implementation, generated telemetry, read-only ROS replay and a static dashboard. This enables deterministic regression tests before adding middleware and physical dynamics. The experimental controller receives a synthetic desired velocity, estimated obstacle geometry and idealized obstacle velocity; it produces a constrained velocity. The simulator integrates the point-tip state and the evaluator independently compares it with ground truth.

```mermaid
flowchart TD
  A[Scripted operator command] --> B[Input smoothing]
  C[Synthetic geometry and tracking] --> D[Estimated obstacle state]
  D --> E[Uncertainty margin and watchdog]
  B --> F[Constrained velocity projection]
  E --> F
  F --> G[Single-integrator tip simulation]
  G --> D
  G --> H[Independent ground truth evaluator]
  H --> I[CSV telemetry and benchmark]
  I --> J[MP4 and offline dashboard]
  I --> K[Read-only ROS 2 replay]
```

### Mathematical formulation

For each disc with center c, radius r, tip radius r_tip and margin m, let h(p)=||p-c||-r-r_tip-m. With n=(p-c)/||p-c||, the velocity constraint is n·u >= n·c_dot - alpha h. This is a local velocity-level linear inequality derived assuming constant margin within each step. The exact projection solves min ||u-u_des||² subject to all halfspaces and componentwise bounds. In 2D, optimum candidates are the desired velocity, orthogonal projections onto individual lines, and intersections of pairs of lines. Reject infeasible candidates and select the smallest objective. Complexity is polynomial in the number of constraints; the exhaustive implementation is not suitable for arbitrary high-dimensional manipulators. A zero velocity fallback is modeled when infeasible, but moving hazards can still approach a stationary instrument.

Fixed condition: constant 2 mm nominal margin; no velocity compensation and no watchdog. Adaptive: 2 mm + 3×1.4 mm nominal noise scale + assumed drift allowance + data-age allowance; first-order input smoothing, idealized obstacle velocity, stale hold. The three-sigma expression is a heuristic, not a calibrated chance constraint, because bias, radial uncertainty, temporal correlation and multiple constraints are not accounted for probabilistically. Margin derivative is omitted. No discrete-time invariance theorem is claimed. Reciprocal tip separation assumes simultaneous execution and does not evaluate full robot links.

### Intended full-scale system

| Workstream | Next technical deliverable | Acceptance evidence | Current status |
|---|---|---|---|
| Controls | 3D Jacobians, constrained SE(3) control, remote center of motion, joint/torque limits | Unit tests against numerical Jacobians; stable simulation trajectories | 2D projection implemented; full kinematics pending |
| Perception | Stereo calibration, segmentation, pose uncertainty | Dataset splits by subject, calibration error, IoU, pose error | Synthetic observations only |
| Safety | Multi-link signed distances, sampled-data robust constraints, prediction | Stress tests, infeasibility policy, ablation, timing distributions | Local CBF-inspired filter implemented |
| Force | Validated contact model, impedance control, force estimation | Force ground truth comparison, sensitivity | Not implemented; no force claims |
| Digital twin | dVRK/AMBF adapter, geometry assets, dynamic validation | Playback agreement and model error | Planar surrogate only |
| Diagnostics | Timestamp, stale sensor, drift/encoder/latency fault injection, explicit state machine | Fault-specific recall, false alarms, recovery tests | Noise/bias/drift and dropout simulated; stale hold only |
| Analytics | JIGSAWS motion/gesture analysis, group-held-out evaluation | Dataset access/license, leakage checks, uncertainty | Synthetic path metrics only |
| User interface | Live ROS 2 application, richer 3D visualization, fault controls | End-to-end integration and usability tests | Offline replay in original release |
| Verification | Requirements and traceability, automated regression, stress campaign | Independent test logs and reviewed hazards | Initial requirements and tests included |

### Milestone gates

M1 (this release): deterministic planar simulator, baseline comparison, code and media. M2: validated 3D research robot model and simulation runtime; no hardware command interface. M3: sensor fusion, robust sampled-data constraints and controlled parameter sweeps. M4: dataset ingestion with permitted data and grouped splits, perception and force simulation. M5: integrated ROS 2 stack, independent safety monitor, real-time profiling. M6: research-grade evaluation with held-out scenarios, statistical uncertainty, ablations, adversarial and fault cases, full technical report and demo suite. These are dependencies and acceptance gates, not promises of completion by a particular date.

## Interfaces

Current Python API run(name, mode, seed, cfg) returns per-arm steps; metrics(rows) aggregates episode-level endpoints. C++ API projects a desired velocity subject to supplied halfspaces. Future transport-neutral state schema should include monotonic timestamp, frame ID, joint position/velocity, tracked geometry, covariance, force validity, source status, and command sequence. All units SI internally. Explicit rejection of invalid timestamps, dimensions and values is required for external adapters. ROS replay publishes only namespaced simulation messages.
