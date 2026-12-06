# SurgiGuard collision avoidance — v0.30.0rc1 research release candidate

**Disposition: nominal benchmark acceptance passed; unrestricted collision avoidance release blocked.** Synthetic research only; not a medical device, certified stop, or clinical task system.

## Architecture
Dual articulated 14-coordinate MuJoCo model; full cross-arm primitive AABB separation; moving sphere geometry; model-specific swept linear joint interpolation; native torque-saturated dynamics; continuous reduced-axis reference MPC; delayed/noisy state and obstacle estimation; heuristic uncertainty reserve; cooperative deadlines; budgeted continuous progress search; stale-observation fallback ablations. The 0.29.3 risk-ranked fallback remains development code; it is not the controller validated by these frozen cohorts.

## Frozen evidence
| Study | Commit | CI run | Artifact | Pairs |
|---|---|---|---|---:|
| Original | 6c85e05102ccd456a4bb3dcf495ac026c890b347 | 47601055982 | 15966614832 | 500 |
| Independent hold ablation | 8132c18a8f8110c420af2b717107ad3c94e2eb24 | 47601539448 | 15967323541 | 100 |

All 600 pairs / 1200 episodes completed. 4 seconds per episode at 2 ms simulation step = 2.4 million physics samples and 240000 decision samples. Paired episodes are not independent; do not combine them into a single binomial safety estimate. The studies have distinct seed populations and policy pairs. Source metrics are preserved in results/collision_release/evidence.json. Archive the CI artifacts privately; GitHub artifacts expire.

| Cohort / policy | Contact episodes | Min gap mm | Tracking proxy passes | p99 ms | Retreat % | Deadline misses |
|---|---:|---:|---:|---:|---:|---:|
| original nominal / fixed_age_reserve | 0/250 | 64.00 | 250/250 | 17.152 | 0.006 | 3 |
| original nominal / stale_aware | 0/250 | 64.00 | 250/250 | 17.154 | 0.006 | 0 |
| original adverse / fixed_age_reserve | 42/250 | -10.00 | 0/250 | 17.374 | 3.570 | 3 |
| original adverse / stale_aware | 126/250 | -10.47 | 0/250 | 17.346 | 8.988 | 4 |
| independent nominal / unconditional_retreat | 0/50 | 64.00 | 50/50 | 17.222 | 0.010 | 0 |
| independent nominal / local_position_hold | 0/50 | 64.00 | 50/50 | 17.184 | 0.010 | 0 |
| independent adverse / unconditional_retreat | 17/50 | -9.52 | 0/50 | 17.463 | 13.400 | 1 |
| independent adverse / local_position_hold | 20/50 | -10.43 | 0/50 | 17.440 | 9.030 | 1 |

All nominal acceptance checks passed, including 64 mm minimum sampled gap, 100% trial proxy passes, p99 <=17.223 ms and <=0.01% retreat. Original nominal 0/250 contact trials per policy, Wilson 95% upper limit 1.51%; independent nominal 0/50 per policy, upper limit 7.13%. Zero observed contact is not zero risk. Three nominal deadline misses occurred in original fixed-age baseline, so p99 acceptance does not prove hard real-time.

All adverse references failed the independent 10 mm geometric reference audit. This indicates the *requested path* did not meet the margin, not that no feasible alternative path exists. Original adverse contact episodes 42/250 fixed-age vs 126/250 stale-aware; paired discordance 6 baseline-only vs 90 challenger-only. Independent adverse retreat 17/50 vs local hold 20/50; paired discordance 0 vs 3. No adverse tracking proxy passed. Position hold is not automatically safer; stationary instruments may be struck. Do not pool or claim causation across distinct studies.

## Scope and limitations
The reference audit evaluates prescribed joint configurations, not reachability or actual surgical task feasibility. The tracking proxy is yaw <=0.1 rad and insertion <=5 mm for >=95% of samples in a trial, together with contact and clearance criteria. Nominal cohort intentionally low threat. AABB overlap is not physical penetration depth. Clearance bound applies to modeled geometry and sampled/interpolated motion. Timing is host-dependent, obstacle prediction and uncertainty reserves are heuristic, simulated local joint sensing is assumed available. No patient data or hardware validation.

## Reproducibility and release gate
Run python -m pytest -q tests/test_collision_release.py; python -m surgiguard.collision_release --require-nominal --out results/collision_release/gate.json. Frozen CI runs above contain the all-trials JSON, aggregate summaries, separate videos and failure report. Earlier modules contain paired experiments, data and native rendered MP4s. The gate checks registered population, counts, acceptance consistency, and explicitly refuses unrestricted release.

## Remaining engineering
1. Finish v0.29.3 development native experiments, document actual outcomes.
2. Add task-level alternative-path planning with independently feasible goal scenarios, not only tracking an infeasible prescribed path.
3. Improve obstacle uncertainty handling and stale-data recovery; evaluate fallback on fresh registered cohorts before selection.
4. Keep reporting contact, clearance, tracking, fallback, deadline misses and limitations; do not hide failures by removing adverse cases.
5. Full 14-axis torque MPC and clinical-grade certification are outside this reduced-reference research release. Do not move to other project modules until user-requested collision avoidance wrap-up criteria are addressed.

This candidate consolidates validated nominal research evidence and reproducibility; it is not final closure of adverse collision avoidance.



## Verified v0.29.3 development evidence
CI 47601767303, job 145931365864, artifact 15966789431: five tests passed, four matched four-second comparisons completed; both retreat and risk-ranked policies recorded zero contacts in this run. Risk-ranked minimum obstacle gaps 23.195, 29.594, 20.743 and 21.235 mm; tracking tolerance fractions 0.3995, 0.3945, 0.4005 and 0.4040; p99 <=17.223 ms. Both policies recorded zero contacts, so no comparative contact reduction was established; historical same-seed timed-controller outcomes differ and remain valid evidence of timing sensitivity. Stale-aware risk action count 17 per dropout scenario; all are unresolved by design. Independent validation required, no universal safety claim.

Independent risk-ranked evaluation protocol: [RISK_REVALIDATION_REPORT.md](RISK_REVALIDATION_REPORT.md). Native execution pending. Candidate remains nominal-only.


Goal-preserving alternative path planning: [GOAL_DETOUR_REPORT.md](GOAL_DETOUR_REPORT.md). Reduced-axis static known-obstacle implementation added; native validation pending. Unrestricted release remains blocked.


## Verified independent risk-ranked validation (rc2)
CI 47602222375, aggregate job 145933845168, artifact 15968300189; all 100 pairs completed. Nominal: 0/50 contacts and 50/50 proxy passes per policy, 64 mm minimum clearance; p99 12.384 ms retreat and 12.276 ms risk-ranked. Adverse: 17/50 vs 19/50 contact episodes, 0/50 proxy passes and 0/50 reference-audit passes for each policy. Paired discordance 0 retreat-only vs 2 risk-only. Minimum clearance -5.198 vs -5.199 mm; p99 17.294 vs 17.296 ms; fallback fractions 14.38% vs 15.03%. Zero deadline misses. The intervention did not demonstrate adverse contact-rate improvement. Both use time-dependent search; no universal safety or superiority claim. Total frozen registered evidence now 700 pairs / 1400 episodes / 2.8 million physics steps / 280000 decisions, not an independent pooled safety sample. All 700 nominal controller episodes passed their cohort criteria. All 350 adverse requested references failed geometric audit. The updated gate includes all three frozen studies and remains blocked for unrestricted release. Next: independently feasible goal detours and integrated moving-obstacle recovery.


## Verified rc3 evidence
CI 47602669568, job 145934215346, artifact 15967642092: five tests passed; both mirrored static fixtures completed. Direct route: 2746 contact samples per fixture, minimum gap -3.518 mm, final yaw error 0.691 rad, no goal reached. Detours: zero contact samples across 8700 physics samples, min executed gap 21.817 mm, both goals reached, independently re-audited geometric lower bound 20.965 mm. Initial planning 474.4 and 478.3 ms. Static known-obstacle, reduced-axis scope. Dynamic execution remains a separate evaluation.

Dynamic goal recovery implementation: [DYNAMIC_GOAL_REPORT.md](DYNAMIC_GOAL_REPORT.md), native results pending.

Registered dynamic goal benchmark: [GOAL_VALIDATION_REPORT.md](GOAL_VALIDATION_REPORT.md), 32 fresh pairs with independent wait-then-detour witness; execution pending. Unrestricted release remains blocked.


## Verified rc4 development evidence
CI 47603291315, job 145936172781, artifact 15967862399. Four tests passed; open-loop 3196 contact samples vs governed zero across 28000 physics samples; all four goals reached in both. Governed minimum gaps -1.641, 7.019, 7.311, 7.249 mm; all four missed 10 mm clearance. p99 <=17.173 ms, zero deadline misses in 2800 governed decisions. Negative AABB proxy does not establish physical penetration. All results are synthetic. rc6 targets the remaining clearance failure in a single-incursion task.

Observation-gated departure: [DEPARTURE_GATE_REPORT.md](DEPARTURE_GATE_REPORT.md), native validation pending.


## Verified rc5 and rc6 independent results
rc5 CI 47603484534: 32/32 pairs; governed controller 0/32 contact episodes, 32/32 goals, 22/32 clearance-plus-goal successes; min gap 2.414 mm, worst cohort p99 17.105 ms, 1 deadline miss. rc6 CI 47603725128: 24/24 pairs; window-governed 0/24 contacts, 24/24 clearance-plus-goal successes, min gap 21.852 mm, worst cohort p99 15.788 ms, 3 deadline misses out of 19200 decisions. Open-loop contacts in all 56 trials. Original wait-at-full-insertion witness failed 56/56 across both studies, despite finishing by deadline; not a bookkeeping error. Retain frozen evidence. rc6 wait/retract fraction ~40–41% includes intentional wait and cannot be interpreted as unnecessary retreat. All adverse references from earlier 700-pair tracking studies remain failed audits. Total registered completed pairs 756 / 1512 controller episodes / 3696000 physics steps (not independent pooled safety samples). New witness constructed after these observed results, so its retrospective audit cannot retroactively count as preregistered. Fresh seeds required for prospective confirmation.

Final prospective protocol: [FINAL_GOAL_VALIDATION_REPORT.md](FINAL_GOAL_VALIDATION_REPORT.md).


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
