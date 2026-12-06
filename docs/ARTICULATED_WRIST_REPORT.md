# v0.16.0 — articulated wrist/gripper prototype

Original geometry derived from this repository's existing synthetic gimbal model; no third-party or manufacturer assets. Preserves the original MJCF and all braking and dual-arm controllers. Adds two distal hinge joints and independently motor-actuated jaws, for seven scalar joints and motors. Masses, armatures and ranges are illustrative SI values, not measured commercial robot parameters. Capsule collision shapes on shaft, wrist and jaws use category 1 / affinity 2 for future fixture contact; self-contact and external category-2 objects are not modeled in this slice. The commanded jaw gap is not a grasp or contact-force validation.

Prior v0.15.0 synthetic braking evidence: push CI 47179517313 succeeded, 38 tests; active 0/84 and passive 81/84 stopping-envelope exceedances, active 0/84 and passive 72/84 unsettled. These results are restricted to the old model and do not transfer to the articulated prototype.

Run: `pip install '.[test,visual,physics]'`, `python -m pytest -q tests/test_articulated_wrist.py`, `MUJOCO_GL=egl python -m surgiguard.articulated_wrist`. FFmpeg and EGL/Mesa required for rendering. The experiment commands coupled proximal, wrist and jaw motion over four seconds; logs actual joint positions, velocities, actuator effort, reference and jaw-tip separation. Produces results/articulated_wrist/motion.csv, summary.json and media/articulated_wrist/v0.16.0_articulated_wrist.mp4 using native camera frames.

Local environment lacks MuJoCo; pip install mujoco==3.3.7 returned No matching distribution found. Native execution and MP4 pending push CI. No new performance measurements claimed. Next: retrieve CI results and media, fix any native issues, then extend the articulated model to dual-arm link-level collision/contact and paired coordinated avoidance experiments. Simulation only.

The native camera renderer uses an explicitly sized 800×600 offscreen buffer; a static regression checks its configuration.
