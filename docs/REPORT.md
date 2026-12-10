# Experimental report — Release 0.1.0

## Abstract

A planar synthetic benchmark compares unassisted goal-seeking motion, fixed-margin constraint filtering, and uncertainty-augmented filtering with smoothing, moving geometry compensation and stale-data hold. Across 240 paired episodes (five task analogues, 16 seeds, three modes), the adaptive mode yielded no observed discrete-time geometric intersections, versus 34/80 fixed-margin and 80/80 unassisted episodes. Adaptive completion fell to 61/80 versus 78/80 for fixed margin. This establishes a reproducible toy-model trade-off, not clinical efficacy or safety assurance.

## Methods

Each 6 s trial uses 25 ms steps (40 Hz), an ideal single-integrator planar tip model, a 2 mm tip radius, componentwise 35 mm/s command limits, proportional goal-seeking and an 8 Hz synthetic perturbation. The same seed generates identical obstacle measurement biases, noise and perturbation phases across conditions. Obstacles are circles with optional sinusoidal motion. A synthetic tracking stream drops out from 1.60 to 2.05 s; the adaptive mode holds after 100 ms data age. No physically modeled forces, robot dynamics or tissue mechanics are present. The multi-arm case includes two tips and symmetric constraints, not link-level collision. Obstacles use idealized velocities in adaptive mode; this is privileged model knowledge, not a validated estimator. A six-millimeter endpoint tolerance defines completion; a trial can complete despite prior violations. A violation is negative ground-truth geometric clearance at a sampled step. Between-step collisions are not evaluated. Multiple arms may contribute to per-step counts. Episodes, not samples, are the unit of comparison.

## Results

| Scenario | Violating episodes raw/fixed/adaptive (of 16) | Completed raw/fixed/adaptive (of 16) |
|---|---|---|
| Soft tissue | 16 / 8 / 0 | 16 / 16 / 12 |
| Orthopedic | 16 / 11 / 0 | 16 / 16 / 15 |
| Endoscopic | 16 / 11 / 0 | 16 / 14 / 2 |
| Multi-instrument | 16 / 0 / 0 | 16 / 16 / 16 |
| Needle path | 16 / 4 / 0 | 16 / 16 / 16 |
| Total | 80 / 34 / 0 | 80 / 78 / 61 |

Adaptive sacrifices 17 completed trials relative to fixed margins. The narrow-passage analogue is the principal failure, illustrating local-filter deadlock and overconservative constraints. The adaptive condition recorded 13 infeasible arm-steps; the fixed condition recorded 2. Zero command on infeasibility is an explicit simulation fallback only. A moving obstacle may strike a stationary tip. The raw baseline was designed to encounter geometry; the observed rates cannot be extrapolated to clinical procedures. The 0/80 result is limited to the particular seeds and scenario set. Repeated modes are paired; no inferential statistics are asserted. A Wilson interval for an independent binomial sample of 80 with zero events would have an upper 95% bound around 4.6%, but independence/representativeness are not established across these five designed geometries.

## Discussion and next experiment

The adaptive method combines several changes; attribution to any one component is not established. A factorial ablation should separate fixed margin, dynamic margin, velocity compensation, stale hold and smoothing. Use held-out scenario geometry and seeds, matched velocity limits, swept sensor noise and bias, and continuous or higher-resolution collision evaluation. Compare with waypoint/trajectory planning to escape local minima. Include detection delay and false intervention metrics for explicit faults. Track task completion, minimum clearance, path length, latency and solver infeasibility as co-primary outcomes. Add calibrated uncertainty estimates and robust handling of infeasible constraints before claiming formal safety. Use full robot geometry and physics with open dVRK/AMBF models, then evaluate on permitted dry-lab data. Commercial interfaces and patient outcome validation are outside current scope.

## Reproduction and verification

Run python -m surgiguard.benchmark --seeds 16 and python -m surgiguard.render. The generated run manifest, per-step telemetry, episode-level metrics and aggregate summary are in results/. Original release: Python 28 tests passed; C++ analytic cases and 1,000 seeded randomized feasibility checks passed. C++ tests check feasibility, not numerical equivalence across all Python conditions. ROS 2 and Docker runtime were unavailable in the original execution environment; their artifacts are source/configuration only. All media is generated from this simulator, not operating-room recordings. GitHub CI status is separate from the original local verification.


## v0.75.0 causal motion conditioning
Add independent three-axis Cartesian velocity low-pass conditioning with exact exponential coefficient, explicit unscaled state, SI timestep and cutoff, and uniform scaling in [0,1]. Eight regression cases added; execution pending. No measured attenuation, native coupling or clinical claim. Existing safety gates must remain downstream and are unchanged. Preserve native validation/video backlog until Actions quota reset. Next: matched synthetic frequency-response and lag benchmark.


## v0.76.0 matched sinusoidal motion benchmark
Add offline steady-state sinusoidal gain and phase-delay estimation using matched input/output samples over integer cycles after a configurable settling interval. Report unscaled filter and scaled output gains separately; reject aliasing and invalid protocols. Four regression cases added; execution pending. No native measurements or clinical claims; retain existing gates and validation/video backlog. Next: mixed voluntary-motion/tremor benchmark.

## v0.77.0 mixed voluntary-motion and tremor benchmark
Add coherent same-axis two-tone projection with separate unscaled gains and matched scaled tracking RMSE against intended velocity. Six regression cases added; execution pending. Synthetic only; no native measurements, clinical claim or safety gate changes. Retain validation/video backlog. Next: motion-conditioning evidence export and integration planning.


## v0.78.0 motion-conditioning evidence export
Add deterministic synthetic two-tone CSV/JSON evidence from the same benchmark run, with SI telemetry, caller-asserted full source SHA and complete protocol. Five regression cases added; execution pending. No native coupling or clinical claims. Preserve downstream safety gates and native validation/video backlog. Next: synthetic orthopedic boundaries.


## v0.79.0 synthetic orthopedic plane clearance
Add independent signed sphere-to-plane clearance in SI units, normalized inward normal and finite geometry validation. Nine regression cases added; execution pending. Infinite static plane and spherical tool proxy only; no native coupling, clinical claim or safety gate changes. Preserve validation/video backlog. Next: bounded normal velocity projection for sampled tool motion.


## Sampled planar velocity projection (v0.80.0)
Add single-plane sampled normal-velocity projection in SI units, preserving tangential and inward motion and preventing further outward motion when penetrating. Nine regression cases added; execution pending. Static plane and constant step velocity only; no native coupling or clinical claim. Existing gates and validation/video backlog retained. Next: multiple-plane constraints and infeasibility handling.


### v0.81.0 — simultaneous orthopedic plane constraints
Dykstra projection preserves the nearest feasible Cartesian command within numerical tolerance for static planes. The non-worsening penetration policy always admits zero velocity; iteration exhaustion raises rather than returning an unchecked command. Five new regression cases pending execution; native integration, CI and video validation remain in the backlog. Synthetic simulation only.


## v0.82.0 matched corner trajectory
Add matched constant-command synthetic corner trajectory benchmark with independent projected/unconstrained paths, signed minimum clearance including initial state, and velocity distortion RMSE. Six regression cases added; execution pending. Static spherical proxy only; no native coupling or clinical claim. Retain all prior gates and native validation/video backlog. Next: boundary evidence export.


## v0.83.0 boundary evidence export
Add deterministic SI CSV and JSON from the same matched corner trajectory, with complete protocol, caller-asserted full source SHA and finite telemetry checks. Five regression cases added; execution pending. Initial-state clearance remains included in summary metrics. Synthetic static geometry only; no native coupling or clinical claims. Preserve existing gates and native validation/video backlog. Next: synthetic stereo projection and visual servoing.


## v0.84.0 rectified synthetic stereo geometry
Add independent ideal rectified pinhole projection and disparity reconstruction, explicit pixel intrinsics and SI baseline/depth, positive-depth and finite-input checks. Nine parameterized regression cases added; execution pending. No image matching, calibration, native coupling or clinical claims. Preserve prior gates and native validation/video backlog. Next: disparity uncertainty and tracking benchmark.


## v0.85.0 stereo depth uncertainty
Add first-order disparity-to-depth standard deviation with fixed calibration, explicit pixel/SI units and finite input/output checks. Six regression cases added; execution pending. Small-noise approximation only, not a confidence bound, native measurement or clinical claim. Existing gates and validation/video backlog retained. Next: synthetic tracking benchmark.


## v0.86.0 synthetic stereo tracking benchmark
Add seeded matched 3D point tracking with right horizontal pixel noise, explicit rejection counts, position/depth RMSE and first-order predicted depth RMS sigma conditional on accepted samples. Seven regression cases added; execution pending. No image matching, native coupling or clinical claims. Prior Windows runner evidence at d46fca97: 191 tests passed, one SciPy DLL application-control failure; native modular twin rendered successfully (2000 steps, 128 parity configurations, zero nominal contact samples). Preserve all gates and remaining validation backlog. Next: bounded Cartesian visual servoing.


## v0.87.0 bounded Cartesian servo
Add same-frame Cartesian proportional velocity command with Euclidean speed cap, sampled no-overshoot bound and zero command for missing target. Nine regression cases added; execution pending. Ideal kinematics only, no native coupling or clinical claim; downstream gates unchanged. Next: matched sampled stereo servo trajectory and dropout metrics.


## v0.88.0 matched stereo servo trajectory
Add matched ideal truth-guided and stereo-guided sampled paths with shared initial state, seeded disparity noise, explicit forced dropout indices, missing-sample counts, post-step tracking RMSE and final error. Six regression cases added; execution pending. No native dynamics, clinical claims or safety gate changes. Retain prior validation and video backlog. Next: deterministic servo evidence export.


## v0.89.0 deterministic stereo servo evidence
Add CSV telemetry and JSON summary from one matched synthetic servo run, with explicit SI post-step time, missing estimate fields, dropout flags, complete protocol and caller-asserted full source SHA. Five regression cases added; execution pending. No native dynamics or clinical claims. Preserve existing gates and validation/video backlog. Next: digital twin integration planning and report evidence inventory.


## v0.90.0 revision-aware evidence inventory
Add a read-only inventory of registered synthetic experiment summaries, distinguishing missing, invalid, other-revision and current-revision evidence. A matching caller-asserted SHA is not authentication or a test pass. No native integration or clinical claim. Regression execution pending; retain native validation and video backlog. Next: connect inventory to consolidated report CLI.


## v0.91.0 consolidated evidence report CLI
Add read-only `python -m surgiguard.evidence_inventory --source-sha SHA` with optional explicit JSON paths `--grasp`, `--suture`, `--motion-conditioning`, `--boundary`, `--stereo-servo`. Deterministic JSON reports provenance and explicitly marks validation not assessed; unreadable or malformed files fail visibly. Four regression cases added; execution pending. No native integration, clinical claim or new measurements. Preserve all gates and validation/video backlog. Next: consolidated native validation backlog and artifact linkage.


## v0.92.0 revision-linked validation backlog
Extend consolidated JSON report with per-experiment pending regression, native integration and artifact review checks, retaining evidence status and source SHA even for other-revision summaries. Current provenance never clears validation requirements. Two regression cases added; execution pending. No new native measurements or clinical claims. Existing gates and video backlog unchanged. Next: explicit artifact manifest linkage with revision and integrity checks.

## v0.93.0 summary artifact integrity
Add optional `--artifact-manifest` JSON mapping registered experiment names to caller-asserted `source_sha` and `summary_sha256`; compare exact bytes of explicitly supplied summary files, report missing/invalid/mismatched/current/other-revision states. No manifest-selected paths, authentication, native validation, or clinical claim. Eight targeted tests passed locally, including the CLI regression, with tested Git blob identities verified; full suite and native validation pending. Preserve all validation backlog and storage mitigation. Next: native evidence generation and report linkage.

## v0.94.0 native modular twin evidence manifest
Add opt-in `python -m surgiguard.modular_twin --source-sha SHA` to label the native summary and produce a deterministic manifest with exact byte counts and SHA-256 digests for summary JSON, motion CSV and URDF. Reject missing/empty artifacts and mismatched revision, and remove stale manifests before execution. Caller-asserted revision, not authentication or validation; video is not covered by this manifest. Five regression cases added; execution pending. No new native measurements or clinical claims. Preserve existing gates and storage mitigation. Next: link native manifests into the consolidated evidence report.

## v0.95.0 consolidated native evidence inspection
Add optional `--native-directory` to the consolidated report. Verify the fixed native manifest schema, caller-asserted revision and actual summary/CSV/URDF bytes; distinguish missing, invalid, tampered, current and other-revision evidence. Reject unexpected manifest filenames; no manifest-selected filesystem paths or inferred validation. Eight regression cases added; execution pending. No native measurements, clinical claims or video verification. Existing gates and storage mitigation unchanged. Next: connect native and experimental execution into a revision-scoped validation protocol.

## v0.96.0 revision-scoped local validation protocol
Add `python -m surgiguard.validation_protocol --source-sha SHA --output NEW_DIR` for a clean matching Git checkout and a fresh output directory outside it. Run targeted regression and independent headless nominal native twin, record subprocess outcomes, logs, JUnit and native integrity report; timeout/failure/missing evidence cannot yield protocol completion. No CI dispatch, media upload, clinical validation or integrated experimental dynamics. Ten regression cases added; execution pending. Full regression, native experimental integration and video review remain pending. Next: connect synthetic experiment evidence generation to the local protocol.

## v0.97.0 independent experimental evidence integration
Extend the local validation protocol with five separately logged experiments: native matched needle grasp, analytical suture, motion conditioning, orthopedic boundary and ideal stereo servo. Collect fixed-path summary/CSV evidence, source SHA and digests; require all five successful subprocesses and current-revision outputs for targeted protocol completion. The experiments remain independent, not coupled dynamics or clinical validation. Six new regression cases and updated protocol cases; execution pending. Full regression, coupled integration and video review remain pending. Next: benchmark result assessment and report completeness.

## v0.98.0 descriptive quantitative benchmark assessment
Add fixed-schema, unit-labelled metrics for all five independent synthetic experiments in the collected evidence report. Preserve legitimate zeros and signed quantities, reject nonfinite or domain-invalid values, and withhold metrics for missing or mismatched revisions. Report metric completeness independently of existing protocol execution completeness; neither establishes performance acceptance or clinical validation. Nine regression cases added; execution pending. Existing gates, frozen models, storage mitigation and native/video validation backlog unchanged. Next: execute targeted regression and resolve integration defects before release.

## v0.99.0 stricter regression evidence gate
Inspect JUnit testcase outcomes and declared suite counters; empty, skipped, malformed, failed, inconsistent or missing reports cannot establish targeted protocol completion. Include regression evidence counts in the JSON report. Ten isolated helper tests passed locally; two additional protocol cases and full integration execution remain pending. No new native measurements or clinical claims. Existing gates, frozen baseline, media backlog and storage mitigation unchanged. Next: execute integrated validation and resolve outstanding failures before a v1.0 release.

## v0.99.1 explicit protocol completeness gate
Require all seven execution, provenance, integrity and benchmark-metric completeness checks before reporting targeted protocol completion; expose named blockers and retain full-regression, coupled-dynamics and media backlog. Twelve isolated gate tests passed locally; tested source and test Git blobs verified. Updated protocol integration cases remain unexecuted; MuJoCo unavailable in local test environment. No new native measurements or clinical claims. Do not label v1.0 ready until integrated validation is executed. Next: run the integrated protocol in a verified native environment, resolve failures and audit evidence.
