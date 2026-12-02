# Development backlog

Each change should preserve the original reference benchmark, introduce tests, and document failures as well as improvements. Work only with simulated systems, never patient-facing or physical surgical robot commands.

1. Separate raw operator signal, smoothing, static constraints, motion prediction and watchdog into independent experiment factors.
2. Add held-out seeds and geometry, measure continuous collision approximations, and test sensor uncertainty and delay sweeps.
3. Address narrow-passage deadlock through collision-free nominal trajectory planning; compare safety and completion against the frozen baseline.
4. Build a simulated articulated robot with verified numerical Jacobians, frame transforms, joint constraints and RCM constraints.
5. Add 3D link-level collision geometry and independent monitor with explicit fault state transitions.
6. Integrate an open surgical research simulator and run ROS 2 runtime tests; document version and reproducible dependencies.
7. Add contact mechanics, force estimation, perception and surgical motion datasets only after verifying access/licensing and validity of ground truth.
8. Publish reproducible experiment datasets, videos, traceability, ablations and technical report updates, with no unsupported clinical claims.

For each development iteration: inspect latest branch state, select a bounded issue, implement code and tests, run available verification, commit without force pushing, and report measured results and outstanding limitations.
