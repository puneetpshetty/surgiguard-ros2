# v0.16.0 — articulated wrist/gripper prototype

Original geometry derived from this repository's existing synthetic gimbal model; no third-party or manufacturer assets. Preserves the original MJCF and all braking and dual-arm controllers. Adds two distal hinge joints and independently motor-actuated jaws, for seven scalar joints and motors. Masses, armatures and ranges are illustrative SI values, not measured commercial robot parameters. Capsule collision shapes on shaft, wrist and jaws use category 1 / affinity 2 for future fixture contact; self-contact and external category-2 objects are not modeled in this slice. The commanded jaw gap is not a grasp or contact-force validation.

Prior v0.15.0 synthetic braking evidence: push CI 47179517313 succeeded, 38 tests; active 0/84 and passive 81/84 stopping-envelope exceedances, active 0/84 and passive 72/84 unsettled. These results are restricted to the old model and do not transfer to the articulated prototype.

Run: `pip install '.[test,visual,physics]'`, `python -m pytest -q tests/test_articulated_wrist.py`, `MUJOCO_GL=egl python -m surgiguard.articulated_wrist`. FFmpeg and EGL/Mesa required for rendering. The experiment commands coupled proximal, wrist and jaw motion over four seconds; logs actual joint positions, velocities, actuator effort, reference and jaw-tip separation. Produces results/articulated_wrist/motion.csv, summary.json and media/articulated_wrist/v0.16.0_articulated_wrist.mp4 using native camera frames.

Local environment lacks MuJoCo; pip install mujoco==3.3.7 returned No matching distribution found. Native execution and MP4 pending push CI. No new performance measurements claimed. Next: retrieve CI results and media, fix any native issues, then extend the articulated model to dual-arm link-level collision/contact and paired coordinated avoidance experiments. Simulation only.

The native camera renderer uses an explicitly sized 800×600 offscreen buffer; a static regression checks its configuration.


## Verified native CI evidence

Push run [47596953145](https://github.com/puneetpshetty/surgiguard-ros2/actions/runs/47596953145), commit a8920b8e690d9122edb614097f4264124a7c4600: both jobs succeeded; native suite 43 passed. Physics artifact 15965441520 includes 2,000 samples over 4 s, measured wrist pitch/yaw excursion 0.9570/0.7487 rad, tracking RMSE 0.03808/0.05953 rad, and jaw tip gap 17.98–29.36 mm. Native MP4 v0.16.0_articulated_wrist.mp4 verified as H.264, 800×600, 100 frames, 4.0 s. Synthetic unloaded model only; these are not safety or clinical performance measurements.
