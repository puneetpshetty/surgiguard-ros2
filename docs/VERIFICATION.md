# Initial verification and hazard register

Research prototype only. This is an educational design-control exercise inspired by risk-management principles; not an ISO/IEC compliance assessment.

| ID | Requirement | Evidence | Status |
|---|---|---|---|
| R01 | Project desired planar velocity onto feasible linear constraints | Python analytic tests; C++ analytic and randomized feasibility cases | Tested in toy model |
| R02 | Reject infeasible and nonfinite constraints/commands with explicit result | Python tests; C++ finite input checks and infeasibility case | Partial; invalid-input coverage incomplete |
| R03 | Bound command components to configured maximum | Python scenario tests and C++ randomized tests | Tested in toy model |
| R04 | Hold simulated motion when tracking age exceeds 100 ms | Watchdog tests for five scenarios | Tested in toy model |
| R05 | Deterministically reproduce episode with identical seed | Python reproducibility test | Tested |
| R06 | Score geometric violations against independent true geometry | Benchmark implementation and CSV evidence | Implemented; independent review pending |
| R07 | Publish read-only ROS replay with no actuator command topic | Code inspection | Runtime verification pending |
| R08 | Account for continuous swept volume, full links and actuator dynamics | Future physics integration | Not implemented |
| R09 | Independent safety-rated emergency behavior | Requires product-specific hardware and system verification | Not implemented |
| R10 | Validate clinical thresholds and performance | Requires clinical expertise, preclinical validation and regulatory processes | Out of scope |

| Hazard | Possible cause | Current research mitigation | Residual limitation |
|---|---|---|---|
| H01 Boundary intersection | Noisy/drifting registration | Margin heuristic, simulated independent ground truth evaluation | No calibrated confidence guarantee |
| H02 Stale tracking | Communication dropout | Simulated stale hold | Moving obstacles can approach stationary tip; no independent stop |
| H03 Constraint infeasibility | Conflicting constraints | Return explicit infeasible flag and zero command | Zero is not guaranteed safe; requires recovery architecture |
| H04 Task deadlock | Overconservative local filter | Completion metrics exposed | Narrow-passage failures remain |
| H05 Unmodeled collisions | Tip-only geometry | Explicit scope limitation | Full tool shaft, links, anatomy absent |
| H06 Timing failures | Deadline miss or timestamp mismatch | Future watchdog and timing instrumentation | No real-time guarantees |
| H07 Misuse as medical device | Confusing research results with clinical validation | Documentation, no actuator interface | User must not deploy clinically |
| H08 Incorrect force assumption | No actual tissue model or force sensor | No force claims in release | Requires validated contact model and measurements |

References for future regulated engineering: ISO 14971, IEC 62304, IEC 80601-2-77. Obtain licensed standards and qualified regulatory advice before applying requirements to a medical device.
