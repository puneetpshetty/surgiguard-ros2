# Final prospective goal witness — v0.30.0rc7

Original witness was an invalid feasibility demonstration: waiting at full insertion in the initial pose could violate clearance during a temporary downward obstacle incursion. Its failed result is preserved. The new fixed offline witness retracts to 55 mm insertion in 1.5 s before the incursion, holds through 6.5 s, then follows a fixed mirrored yaw/insertion detour ending at the original goal at 13.7 s. It is not derived from controller telemetry, and is never used by the online controller. Full geometry sampled at 20 ms, including every path knot to ensure monotone interpolation, minus obstacle Lipschitz travel bound. This is a model-specific geometric reference witness, not a dynamic or clinical guarantee. Audit all 56 historical goal scenarios post hoc, separately. Freeze 24 fresh prospective pairs (600000–600023), 12 per moving and dropout cohort, same unmodified rc6 departure-window controller, same distributions and 16 s horizon. Require all independently audited witnesses >=10 mm and finish, zero observed contact episodes, >=95% goal-plus-clearance success per cohort, p99 <20 ms; disclose deadline misses, intentional waiting and unresolved states. No tuning after seeing outcomes. Both historical and prospective results retained even if they fail. A release may only be scoped synthetic research, never unrestricted safety. Native CI pending.


# v0.30.0 — scoped collision avoidance research release

**Disposition:** the finite registered nominal reference-tracking benchmark and prospective single-transient-obstacle goal benchmark pass. This closes the defined collision avoidance research milestone, contingent on final regression and evidence gate. No unrestricted safety approval.

## Verified prospective results

Source commit 44c7dfcce130983ee7098e9e7c4ab367e3863add; CI 47604345956, aggregate job 145939899477, artifact 15968543086. All four native shards, aggregate, retrospective witness audit and native video succeeded. Seeds 600000–600023; 12 moving and 12 dropout cases; unchanged rc6 controller. Open loop contact episodes 24/24; gated controller 0/24. Both reach the final goal, but only the gated controller achieves 24/24 goal-plus-clearance successes. Minimum actual sampled AABB gap 21.888 mm; prospective geometric witness minimum bound 19.938 mm (from all-trials artifact); 24/24 witnesses pass. Moving p99 15.592 ms, dropout p99 10.323 ms. Five deadline misses in 19,200 online decisions (0.026%). Unresolved fractions 0.385% and 1.344%; wait/retract 40.927% and 40.344%. Intentional wait is part of the task, not an estimate of unnecessary retreat. Zero contact observations are not a proof of zero risk: each 12-case cohort Wilson 95% contact upper limit 24.25%. Independent fixed seeds are not all possible disturbances.

Retrospective witness audit job 145939440976 artifact 15968024164: revised independent retract-wait-detour geometric witness 56/56, min 19.820 mm. Original failed 56 witnesses retained, not retroactively replaced. This offline reference uses the obstacle schedule only in the auditor; no future obstacle state is fed to the runtime controller. It is not a dynamic proof.

## Total frozen experimental evidence

780 registered pairs, 1,560 native controller episodes and 4,080,000 physics samples: 700 reference-tracking pairs (4 s each) and 80 goal-reaching pairs (16 s each). Additional fixed development fixtures and geometric audits not counted. All 700 nominal reference-tracking controller episodes passed; 241 adverse reference-tracking episodes with contact among 700 adverse controller episodes, all adverse prescribed reference paths fail geometric clearance audit. rc5 32/32 goals and zero contacts for governed detour but 22/32 sufficient-clearance successes; rc6 24/24 goals and sufficient clearance, initial witness failed; rc7 24/24 goals, clearance and independent witness. Distinct frozen studies, do not pool as independent safety probabilities.

## Reproduce

- pip install '.[test,visual,physics,mpc]'
- python -m pytest -q
- python -m surgiguard.final_collision_release --require-scoped
- See FINAL_GOAL_VALIDATION_REPORT.md for prospective protocol and workflow 47604345956. Native video artifact 15968223721. Source summaries: results/collision_release/evidence.json and goal_studies.json.
- Offline use only. No patient data, no device integration, no clinical claim.

## Closure and residual research limitations

Scope includes original dual-arm articulated synthetic model, static known-obstacle lattice detours, transient moving-obstacle detour execution, delayed noisy observation and bounded dropout with intact local joint feedback, and a task-specific observed obstacle-return gate. Initial offline A* planning is not part of the online 20 ms loop. Waiting/retraction is frequent in this task, and the 5% unnecessary-retreat target is passed only in the separate low-threat nominal tracking benchmark; do not claim an adverse unnecessary-retreat measurement. A task with arbitrary recurring or stationary obstructions may never release the gate. Historical adverse failures remain. Hardware, local encoder loss, tissue interaction, general multi-axis online replanning, real-time scheduling certification and clinical validation are outside this release. Continue next project module with realistic model geometry and ROS 2 integration; treat further generalization as future research, not a passed safety guarantee.
