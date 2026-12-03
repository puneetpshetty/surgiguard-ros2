# v0.15.0 — Corrected active/passive braking experiment

## Integrity correction

Inspection of brake_calibration.py in v0.14.0 confirms that the computed, clipped control vector was never assigned to data.ctrl before mj_step. Previous v0.13–0.14 trajectories therefore characterize the original model with zero actuator command; their saturation column describes requested, not applied, effort. The legacy module and historical results paths remain unchanged, but they must not be interpreted as active-braking evidence. A passing historical CI workflow does not rectify this defect.

The new brake_active.py writes the bounded command explicitly before each physics step, then logs actual control and actuator force alongside requested and applied-command saturation flags. Passive mode explicitly applies zero effort. The same model, pose, initial velocity and delay are paired across modes.

## Experimental protocol

84 fixture pairs (168 runs configured): all 72 historical single-axis configurations, plus 12 coupled yaw/pitch/insertion configurations. Integration timestep is model-defined (2 ms for the original gimbal). A terminal 100 ms quiet interval must satisfy all three velocity thresholds. Missing or nonuniform timestamps are rejected. Maximum displacement is recorded on every axis; the original conditional stopping formula is tested only on initially excited axes, with cross-axis displacement reported separately. The experiment is restricted to the original one-motor-per-joint gimbal and assumes unit motor gain and transmission. No force-calibrated tissue model, contact, clinical thresholds or general stopping guarantee is established. Actuator force is read after mj_step and represents the engine step's force evaluation; position and velocity are post-step samples. The first row is an initialized state with placeholder zero command/force values.

## Verification and media

Local reconstructed module tests: five passed and one native MuJoCo test skipped (engine unavailable). The fake-engine test checks that both the clipped active command and explicit zero passive command reach mj_step. Other tests check sampling integrity, coupled-axis displacement, dwell and fixture counts. This is not native physics verification. CI will execute the native comparison, including the regression that actuator force and motion differ between active and passive runs, and generate:

- results/brake_active/summary.json and 168 individual CSV traces
- media/brake_active/v0.15.0_velocity.png
- media/brake_active/v0.15.0_active_vs_passive.mp4 (side-by-side 3D shaft animation driven by recorded native physics; not a native camera render)

Reproduce with pip install '.[test,visual,physics]', python -m pytest -q tests/test_brake_active.py and python -m surgiguard.brake_active. Native results and video pending CI. No new physics performance claims.

Next: retrieve executed measurements, characterize the failed envelopes, and develop representative integrated articulated models. Do not use the old passive data to calibrate an active stopping envelope.
