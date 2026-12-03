# v0.10.0 — Native dual articulated fixture

Prior v0.9.0 push CI run [47025289514](https://github.com/puneetpshetty/surgiguard-ros2/actions/runs/47025289514) passed both jobs, including native contact regression and benchmark. Contact artifact 15681555756 (608578 bytes) was present and unexpired. Individual force values were not retrieved.

This milestone duplicates the original gimbal joint tree with unique names and complementary collision masks. Only inter-arm shaft capsules and tip spheres collide; frames and bases are not collision enabled. Compare simultaneous conflicting yaw requests with a two-second staggered reference schedule at three pivot separations. This is an open-loop scheduling ablation, not an online planner. Report native normal force, sampled full shaft/tip geometric clearance and requested yaw error. The model is an original surrogate, not a commercial robot. No clinical claims.

Reproduce with pip install -e '.[test,visual,physics]' and python -m pytest tests/test_native_dual.py; python -m surgiguard.native_dual. Outputs six CSV traces, JSON, plot and telemetry animation. Native execution and new numerical results pending push CI; no local execution claimed. The test asserts contact reduction as a hypothesis. Next: inspect CI and replace fixed scheduling with feedback coordination.
