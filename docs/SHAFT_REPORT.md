# v0.6.0 — Independent 3D shaft clearance audit

## Scope and mathematical method

This is an offline geometry research experiment, not a physical surgical controller. Each shaft is modeled as a closed 3D capsule: a line segment with a uniform radius. The signed clearance proxy is the minimum centerline distance minus the sum of radii. Negative values denote capsule overlap, not a force or validated penetration depth. Static segment distance minimizes a convex quadratic in two segment parameters over the unit square. Enumerate the four edge minimizers (including degenerate segments), plus an unconstrained least-squares minimizer when feasible, and take the minimum. Segment parallelism is handled by the edge candidates.

For each interval, assume the four endpoints interpolate linearly in normalized time t in [0,1]. Let L be the sum of the maximum endpoint displacement of each capsule. For every pair of segment parameters, relative point displacement is bounded by L times the change in t. Minimizing over both parameters preserves this Lipschitz bound for distance. On a uniform grid with N subintervals, the closest sampled time is at most 1/(2N) from any time in the interval. Consequently sampled minimum minus L/(2N) is a lower bound in exact arithmetic. Subtract a supplied nonnegative total geometric error bound for an additional robust warning. This is not a statistical confidence interval. Floating-point roundoff is not formally bounded; do not use the routine as a safety-rated predicate.

## Reproducible experiment

`python -m surgiguard.shaft_benchmark --seeds 32`

Four analytic synthetic fixture families, 32 seeds each, with two perpendicular segments whose projections intersect, radius 2 mm each, random lateral offsets and initial gap. Sweep crossings pass from one side to the other between frames; static overlaps put the shafts inside combined radius; near misses have nominal positive gap; clear fixtures move apart. The analytic minimum is the minimum absolute vertical separation minus 4 mm, with zero separation for sign changes. Both shaft endpoint distances and full interval audit are compared to this independent reference. Tip-only comparator checks the two designated tips at the start and end only. Deliberately constructed challenge cases, not representative surgical data. The 1 mm uncertainty allowance is illustrative.

| Fixture | Nominal contact | Tip-only endpoint flags | Shaft endpoint flags | Interval lower-bound flags | With 1 mm uncertainty |
|---|---:|---:|---:|---:|---:|
| Sweep crossing | 32 | 0 | 0 | 32 | 32 |
| Shaft overlap | 32 | 0 | 32 | 32 | 32 |
| Near miss | 0 | 0 | 0 | 0 | 17 |
| Clear | 0 | 0 | 0 | 0 | 0 |

128 trials. Nominal interval audit flagged all 64 analytically positive contact cases and none of the 64 clear cases in these fixtures. The uncertainty-augmented lower bound flagged 17 nominally clear near misses; these are possible contacts under the assumed bound, not observed contacts. Maximum nominal lower-bound excess over the analytic reference was 4.34e-19 m, consistent with floating-point roundoff. No real-world recall or specificity claim follows.

Local Python 3.13 / NumPy 2.3.5: 13 targeted pytest cases passed, including 30 randomized coarse-versus-dense interval comparisons. The CSV, JSON, plot and 6.1 s MP4 were generated locally. Earlier release CI run 46905660068 for commit 317be364 reported success and a non-expired simulation artifact; this is separate from new release verification. The full prior test suite was not rerun locally in this iteration. CI is configured to regenerate the new outputs.

## Next steps

Integrate capsule geometry with the RCM kinematics and a second instrument, implement conservative nonlinear motion bounds and robust monitoring state transitions, then compare closed-loop collision-aware tracking to the unmodified reference. Current fixtures are prescribed segment translations, not constrained robot motion. No shaft avoidance controller, physics model, clinical threshold, calibrated uncertainty or real-time guarantee is established. The previous planar swept audit is independent and unchanged.
