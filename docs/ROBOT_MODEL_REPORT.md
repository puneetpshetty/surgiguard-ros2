# v0.8.0 — Articulated robot and torque-driven dynamics

## Scope

Original idealized gimbal/slider research surrogate, not a dVRK or commercial robot model. The model has a fixed remote center of motion, nested yaw and pitch revolute joints and an insertion prismatic joint. The articulated render uses box frames, a cylindrical shaft, a base and a slider carriage. It visualizes the executed lumped-model trajectory; it is not a MuJoCo render. The MJCF model has separate distributed rigid-body masses, geometric inertias and actuator limits and shares the analytical tip kinematics but not the lumped dynamics. Contact is deliberately disabled in all MJCF geometries. No physical robot or proprietary assets are used.

## Dynamics

Let q=(y,p,r). The lumped model uses kinetic energy 0.5*(Jy+m*r^2*cos(p)^2)*dy^2 + 0.5*(Jp+m*r^2)*dp^2 + 0.5*m*dr^2, potential m*g*r*cos(p)*cos(y), and diagonal viscous damping. Euler-Lagrange equations yield a diagonal inertia and coupled Coriolis terms. The 0.12 kg point mass, constant gimbal inertias 0.003 and 0.002 kg m^2, damping and effort limits are illustrative, not identified parameters. Integrate using fixed-step RK4 and zero-order held effort, rejecting trajectories outside the modeled joint envelope; this is not hard-stop physics. Baseline PD uses mass-scaled position and velocity feedback; compensated PD adds reference acceleration and exact model Coriolis, gravity and friction terms. Because plant and compensator share the same model, these are optimistic nominal results, not robustness evidence.

## Executed experiment

Python 3.13, NumPy 2.3.5, Matplotlib 3.10.8; two deterministic 4-second runs at 500 Hz. The local environment used a reconstructed RCM module containing the same tip and Jacobian mathematical functions, rather than a full checkout. Seven targeted pytest cases passed, including numerical gravity gradient and Jacobian checks, short unforced energy conservation, actuator limits and tracking. Generated CSV for each mode, JSON, tracking plot, articulated model image and 4.17-second MP4.

| Mode | Tip RMSE mm | Peak error mm | Effort-saturated steps |
|---|---:|---:|---:|
| Mass-scaled PD | 23.5041 | 24.5022 | 0 |
| Dynamic compensation | 0.1912 | 1.2653 | 0 |

The baseline intentionally lacks gravity compensation. The large improvement is driven substantially by removal of gravity-induced insertion error; it is not a fair comparison against an already gravity-compensated industry controller. No parameter uncertainty, contact, real actuator dynamics, link flexibility, dual-arm safety or clinical validation is included. All data are synthetic.

Reproduce: python -m pytest tests/test_robot_model.py; python -m surgiguard.robot_benchmark. CI regenerates results/robot and media.

## Native physics gate

MuJoCo 3.3.7 was not installed locally. Installation failed because the runtime could not resolve the package index. ROS 2 was also unavailable. models/gimbal.xml and optional tests are authored but native loading, kinematic cross-checks and engine stepping remain unverified. Separate CI job installs the pinned engine and executes these tests. Do not claim native physics execution until verified. With a local install, run pip install -e '.[test,physics]' and python -m pytest tests/test_mujoco_gimbal.py.

Next: verify native engine execution, add contact-enabled dual-arm models and independent collision monitoring, then integrate an open licensed research manipulator and ROS 2 simulation. Preserve the previous synthetic tracking baselines.
