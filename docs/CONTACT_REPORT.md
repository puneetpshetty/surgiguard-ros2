# v0.9.0 — Native axial contact experiment

## Verified prerequisite

The v0.8.0 GitHub Actions push run 46931292401 succeeded on both verify and physics jobs. Native MuJoCo installation and original gimbal kinematics/actuation tests succeeded. The original simulation artifact 15634373036 (15,412,473 bytes) was present and not expired at inspection. This evidence is for v0.8.0, not for this new contact experiment.

## Experiment

Preserve the original gimbal MJCF and derive a separate contact-enabled XML in memory. Only the instrument's 4 mm radius tip sphere and an original rigid sphere obstacle participate in contact. All other robot geometries retain their original disabled collision flags. Three synthetic axial sphere geometries, each compared under unrestricted and guarded insertion, are prescribed. The four-second approach/hold/retreat trajectory commands 105 to 155 mm insertion at zero yaw and pitch. The gravity/bias-compensated feedback gains and actuator limits are held constant between modes. The guarded reference caps insertion at obstacle center minus obstacle radius, tip radius, and an illustrative 3 mm margin. It is a reference clip, not an invariant or a robust collision avoidance guarantee. Overshoot, registration error, nonaxial motion, moving obstacles, other links and physical braking dynamics are not protected. Native engine normal contact force and independently computed sampled sphere clearance are reported; force is not a clinical tissue force estimate. Requested-reference RMSE and intervention duration expose the intentional loss of task completion.

Run from repository root:
```
pip install -e '.[test,visual,physics]'
python -m pytest -q tests/test_contact_benchmark.py
python -m surgiguard.contact_benchmark
```

The benchmark generates six CSV traces, JSON summary, clearance/force comparison PNG and a side-by-side 3D telemetry animation MP4. The animation depicts native engine positions rather than an engine-camera render. No external model assets or clinical data are used.

## Evidence and limitations

Local Python execution: 8 tests passed, 1 native test skipped; source and tests compiled. Local installation of MuJoCo 3.3.7 failed because the available package index did not supply the wheel. No new native force, clearance, video or episode measurements have been obtained locally. The physics CI job is extended to execute the native regression and benchmark and upload separate contact artifacts. The asserted native regression targets are hypotheses until that run is observed successful. Prior v0.8.0 evidence remains unchanged. Future iterations should retrieve and report actual native results, extend collision-enabled shaft/link geometry and test a two-arm dynamic fixture before broader surgical task experiments.

Offline synthetic research only. Not a surgical robot interface, clinical model, or safety-rated system.
