# v0.3.0 — Reference velocity feedforward
The original v0.2 controller is unchanged. The new simulation uses analytic reference velocity at the current time plus proportional position feedback. For the ideal spherical RCM Jacobian, the three columns are mutually orthogonal, so the damped least-squares objective separates into three scalar quadratics. Clipping their minimizers to the intersection of rate and one-step position bounds is the exact box-constrained solution for this model; it is not a general manipulator QP. The baseline uses the next reference position as before. No claim of improvement from box optimization alone is made.

An independently executed JavaScript numerical reproduction of both algorithms (1200 steps per trajectory, 100 Hz, first 200 excluded) produced the following synthetic tip RMSE in mm:
| Path | Baseline | Feedforward |
|---|---:|---:|
| Circle | 6.371685 | 0.143502 |
| Insertion | 6.254883 | 0.140382 |
| Sweep | 9.395769 | 0.238749 |

The reproduced baseline agrees with the previously recorded Python results to floating-point precision. The new Python implementation and pytest suite have not been executed in this run; CI verification is pending. The numerical reproduction is not a substitute for testing the committed Python implementation. The experiment uses perfect analytic reference derivatives and ideal kinematics, not noisy surgeon input, dynamics or clinical data. No safety or physical accuracy claim is made.

Run python -m surgiguard.rcm_compare to generate six CSV traces, JSON summary, comparison plot and 12-second MP4. Media generation is configured in CI but not verified in this run. Next: planar planning and paired safety/completion evaluation.
