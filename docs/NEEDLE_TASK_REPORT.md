# Synthetic needle baseline v0.39.0
Original 12 mm radius semicircular needle, 16 capsule segments, rigid virtual grasp on needle-driver wrist. Four-second joint-space reference, independent native FK target and measured tip telemetry, 2000 physics steps, 5 mm RMSE regression gate, native MP4. Needle contacts deliberately disabled; no grasp mechanics, puncture, tissue, suturing or safety claim. CI pending. Next add physical contact and independently defined task targets.


## v0.40.0
v0.39.0 native run 47646932493: 2 tests passed, 2000 samples, tip RMSE 2.836049 mm, maximum 4.071312 mm, zero contact samples with needle contacts disabled. Artifact 15986790739; general run 47646932597 succeeded. New independent world-frame closed path and bounded damped least-squares IK on six arm-A axes; 5 mm RMSE gate and nontrivial motion test. Native CI pending; rigid grasp remains, no tissue or physical grasp claim. Next contact-enabled grasp and tissue surrogate.

## v0.41.0
v0.40.0 native CI 47652874702 passed four tests; 2000 samples, Cartesian tip RMSE 0.675786 mm, maximum 0.829278 mm, zero contact samples with needle collisions disabled. Artifact 15989530417; general CI 47652874754 succeeded. New separate selective needle contact experiment against fixed compliant sphere, positive and distant negative controls, sampled normal force and native MP4. CI pending. Rigid virtual grasp retained; no physical grasp, tissue deformation or puncture claim.


## v0.42.0
v0.41.0 native CI 47658573719 passed six tests including positive and negative controls; artifact 15991209102 reports 32/100 contact frames, peak sampled normal force 0.166876 N, tip RMSE 3.495474 mm. General CI 47658573734 passed. Separate spring-mounted surrogate adds one passive slide DOF (80 N/m, 0.4 N s/m), retaining 16 controlled robot axes; displacement telemetry and positive/negative tests, native MP4. Native validation pending. No tissue constitutive model, physical grasp or puncture claim.


## v0.42.1
Native CI 47664430323, job 146129056317: 6 passed, 2 failed, both mount controls rejected by strict 16-axis setup before simulation. No artifact generated. General CI 47664430333 succeeded. Separate 17-DOF loader now checks joint names, addresses and 16 actuator mappings without weakening robot-only validation. Existing acceptance tests unchanged; added strict-loader rejection regression. Corrected native runtime and MP4 pending.


## v0.48.0 simulated scalar haptic cue
Add independent opposing normal-force cue with 0.12 N amplitude and 0.6 N/s slew limits, explicit units and invalid-state rejection. These are synthetic parameters, not hardware ratings. No coupling to robot control, passivity or clinical claim. Existing matched sweep remains unchanged; latest queue run 47859748370 failed before runner assignment, with no artifacts. Native integration and matched comparison remain pending.


## v0.49.0 native force trace haptic replay
Export physics-rate simulated haptic cue alongside measured contact magnitude in the disturbance experiment, with peak amplitude and slew metrics and native regression. Offline replay is independent of robot control; no passivity or hardware claim. Prior v0.48 general CI 47885720409 failed before runner assignment, zero artifacts; new native evidence pending. Matched signed-load comparison remains next.


## v0.50.0 matched trace analysis
Add matched zero-load versus signed-load trace comparison with strict 500 Hz protocol checks, pre-pulse equality and pulse/post-pulse paired force RMSE and haptic cue RMSE. Synthetic analysis only; native execution pending until Actions quota resets January 1, 2027.


## v0.51.0 same-revision matched sweep telemetry
Persist per-case haptic telemetry and a matched zero-load comparison using a fresh control simulation under the same source revision for each nonzero trial. Preserve the registered ledger and existing gates; no cross-revision trace pairing. Native execution remains unvalidated while Actions quota is exhausted.


## v0.52.0 registered benchmark inventory
Add read-only `python -m surgiguard.force_sweep_queue --benchmark` JSON inventory of seven registered cases, explicitly distinguishing missing, unpaired and paired evidence. Validate case/load identity, same-revision control provenance and finite nonnegative paired RMSE. Preserve source SHA per row; cross-revision aggregation is descriptive, not a controlled comparison. Regression added; execution pending due to Actions quota. No new native measurements.


## v0.53.0 benchmark visualization
Add read-only SVG visualization of registered paired force/haptic RMSE in mN, preserving missing/unpaired status and genuine zero values. Cross-revision display is descriptive only. Regression added; native validation pending due to Actions quota.
Run `python -m surgiguard.force_sweep_queue --benchmark-svg benchmark.svg`.


## v0.54.0 benchmark CSV export
Add read-only benchmark CSV export with explicit evidence status and source revision, preserving missing values as empty fields and genuine zero RMSE as numeric zero. No new native measurements; validation pending. Run `python -m surgiguard.force_sweep_queue --benchmark-csv benchmark.csv`. Cross-revision results remain descriptive only.


## v0.54.1 unpaired evidence provenance
Preserve the recorded source revision for unpaired benchmark rows in JSON and CSV without promoting them to paired evidence or filling missing metrics. Add regression for mismatched control revision and absent evidence. No new native measurements; execution pending.

## v0.55.0 synthetic planar pinch screen
Add a separate quasi-static two-contact Coulomb feasibility screen with equal prescribed normal forces, explicit SI units, signed tangential load and moment, and per-contact friction margin. Eight isolated local pytest cases passed (balanced load, signed moments, zero friction, invalid inputs). This is not native physical grasp, force closure, dynamic slip or clinical evidence. Existing virtual grasp and force-control experiments remain unchanged. Native CI deferred until quota reset; next build a free-needle contact fixture with positive and negative controls.


## v0.56.0 isolated free-needle contact fixture
Add an independent native MJCF capsule with six free degrees of freedom and two fixed opposing jaw surfaces, named per-jaw solver normal-force telemetry, and positive overlap/negative clearance controls. This is an initial contact fixture, not dynamic retention, actuated grasp, tissue or clinical evidence. Native tests pending; next add tangential load and retention measurement. Preserve all earlier experiments.

## v0.57.0 tangential needle response trace
Add fresh-state constant world-Y loading after a configurable settling interval, with elapsed time, signed needle displacement and independent jaw normal forces in SI units. Native clearance controls compare signed displacement against semi-implicit free-body integration; invalid input regressions added. Native execution pending; no retention or slip performance claim. Next compare closed-jaw retention and clearance under matched loads.


## v0.58.0 matched retention controls
Add matched fixed-jaw overlap and clearance trials with identical signed load, friction, timestep and settling protocol. Report peak absolute displacement and bilateral contact fraction for each trial; no pass threshold or native performance claim. Native regression execution pending.


## v0.59.0 matched retention sweep
Add a deterministic friction/load matrix of independent matched overlap and clearance trials, with signed loads in N, dimensionless friction and explicit step counts. Reject empty, duplicate and invalid conditions. Protocol regressions added; native execution pending. No physical retention performance or clinical claim.


## v0.60.0 actuated synthetic pinch fixture
Add independent opposing slide-joint jaws with bounded position commands and actuator force, retaining the free needle and fixed-gap controls. SI units; synthetic parameters only. XML structure, invalid inputs and native closure regressions added; execution pending. No measured grasp or clinical claim. Next record closure telemetry and matched loaded retention.


## v0.61.0 actuated closure and load telemetry
Add fresh-state open/closed actuated trials with named joint travel, bilateral solver normal forces, signed needle displacement, time and applied load in SI units. Explicit closure/load phases and signed free-body negative controls; no retention acceptance threshold. Six regression cases added; native execution pending. Next summarize matched loaded-phase retention and slip metrics.


## v0.62.0 matched actuated loaded-phase metrics
Compare independent open and closed trials with identical load and timing. Report peak absolute and final signed slip relative to last closure sample, bilateral contact fraction and mean absolute normal-force asymmetry. Reject invalid timebase, load protocol and negative normals. Six regression cases added; execution pending. Final slip is measured under load, not residual after release. No native performance or clinical claim. Next add unload phase and retention evidence export.


## v0.63.0 controlled external-load removal
Add optional zero-force unloading with jaw commands held fixed and separate residual signed slip, peak unload displacement and bilateral contact fraction. Preserve default trace behavior and loaded metrics. Six regression cases added; execution pending. No native performance or clinical claim.


## v0.64.0 matched actuated unloading
Compare independent open and closed trials through force removal with identical timing, signed load and friction. Check matched trace length and timebase; report existing loaded and residual slip metrics separately. Six regression cases added; execution pending. No new native measurements or clinical claims. Next export phase-labelled telemetry and provenance.


## v0.65.0 phase-labelled grasp evidence export
Add deterministic CSV and JSON serialization of validated matched unloading traces, explicit SI columns, sample-index phase labels (including zero load), recomputed metrics and caller-supplied full source SHA. Seven regression cases added; execution pending. No new native measurements or clinical claims. Next integrate native experiment runner and artifact generation.


## v0.66.0 native grasp evidence runner
Add a native matched-unloading CLI producing validated CSV and JSON in a new output directory; explicit source SHA and protocol parameters. Regression execution pending; no new native measurements. Video rendering remains pending.

Run `python -m surgiguard.needle_grasp_runner evidence/grasp --source-sha <full-sha>` from the matching checkout. Existing output directories are rejected.


## v0.67.0 optional native grasp video
Add opt-in paired native MuJoCo rendering via a post-step callback, sampled every 20 physics steps at 25 fps, open trial left and closed trial right. Existing CSV/JSON protocol and gates retained. Requires imageio/FFmpeg and working GL. Callback regression added; tests and MP4 execution pending. No new measurements or clinical claims. Next synthetic tissue interaction.

Use `--video` on the grasp runner to generate `matched.mp4`; the default remains telemetry only.


## v0.68.0 synthetic indentation surrogate
Add an independent unilateral Kelvin-Voigt indentation law with SI stiffness, damping, signed depth and velocity, nonadhesive reaction clipping and finite-input checks. Ten analytical regression cases added; execution pending. No native coupling, puncture, biological calibration or clinical claim. Preserve prior grasp and force-control gates. Next add a controlled indentation trajectory and force/work telemetry, then a separately scoped puncture state model. Native validation and video backlog remains pending until Actions quota resets.


## v0.69.0 prescribed indentation cycle
Add triangular loading/unloading with midpoint SI telemetry (phase, time, depth, velocity, compressive force, cumulative signed work in J). Separate interval velocities avoid reversal ambiguity. Seven regression cases cover elastic work cancellation, damped work and invalid protocols; execution pending. Synthetic analytical model only, no puncture or native coupling. Preserve existing gates and validation/video backlog. Next: synthetic puncture state transition.


## v0.70.0 synthetic puncture state
Add a caller-carried irreversible single-site puncture flag, advancing-contact force threshold and lower constant advancing resistance after puncture. Withdrawal and separation produce zero post-puncture force; no healing, fracture energy, native coupling or biological calibration. Nine regression cases added; execution pending. Existing indentation, grasp and force gates unchanged. Native validation and video backlog retained. Next add sampled puncture trajectory and event telemetry.

## v0.71.0 sampled puncture trajectory

Add sampled triangular puncture trajectory with persistent state, zero-based first-event index (or None), SI force/work telemetry and five regression cases. Midpoint detection is resolution-dependent; no fracture-energy, native coupling or clinical claim. Tests and native video pending; retain validation backlog. Next: synthetic suture tension model.


## v0.72.0 synthetic suture tension
Add independent unilateral Kelvin-Voigt filament tension with explicit SI rest length, stiffness, damping and signed length rate. Slack carries zero force; shortening cannot produce compression. Twelve regression cases added; execution pending. No knot, rupture, biological calibration or native coupling. Preserve all prior gates and validation/video backlog. Next: prescribed tensile loading cycle and work telemetry.


## v0.73.0 prescribed suture loading cycle
Add triangular length trajectories with midpoint SI tension and signed work telemetry, slack controls and nine regression cases. Execution pending; no native coupling, knot, rupture or clinical claim. Preserve prior gates and validation/video backlog. Next: synthetic suture evidence export.


## v0.74.0 synthetic suture evidence export
Add deterministic SI CSV and JSON summary with caller-supplied full source SHA, complete protocol, sample count, peak tension and net signed work. Six regression cases added; execution pending. Provenance is caller asserted, not independently authenticated. Analytical simulation only; no native measurements, clinical claims or new video. Preserve prior gates and validation backlog. Next: tremor filtering and motion scaling.
