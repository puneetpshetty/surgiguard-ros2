# SurgiGuard | Surgical robotics safety research platform

**Release 0.8.0 — articulated robot research surrogate, not a medical device.**

Latest milestone: an original 3-DOF gimbal/slider model, executed torque-driven tracking experiments and reproducible articulated video. See [robot model report](docs/ROBOT_MODEL_REPORT.md). Native MuJoCo and ROS 2 execution remain separate verification gates; the MJCF is not a commercial robot model.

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
