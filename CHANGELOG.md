## v0.99.239 integrated evidence invalid path handling
Reject malformed integrated JSON path arguments as nonpassing evidence instead of propagating attribute or type errors. Three regression cases added; runtime tests pending. Native Windows pipe recovery, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.238 nonregular integrated evidence rejection
Reject nonregular integrated JSON evidence paths before reading, preventing a FIFO from blocking release qualification. Add a directory regression that verifies no read is attempted. Runtime tests pending; native Windows pipe recovery, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.237 release publication error preservation
Preserve the original publication exception if staging cleanup also fails, attaching the cleanup error as an exception note. Add a regression for simultaneous replacement and cleanup failures. Runtime tests pending; native Windows pipe recovery, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.236 release staging cleanup after publication
Avoid unlinking the staging pathname after successful atomic replacement, when it may already belong to another writer. Preserve failure cleanup and add a regression for pathname reuse after publication. Runtime tests pending; native Windows pipe recovery, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.235 release staging ownership
Preserve an existing staging file when exclusive creation fails; only clean up a staging file created by the current invocation. Add a collision regression. Runtime tests pending; native Windows pipe recovery, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.234 atomic release report publication
Serialize release evidence before writing, stage the report in the output directory and atomically replace the final report; remove staging residue on publication failure. Add a publication-failure regression. Runtime tests pending; native Windows pipe recovery, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.233 post-audit checkout verification
Reverify the pinned checkout after independent audits and before publishing the release report, rejecting changes during audit execution. Add a regression for late checkout mutation and update orchestration verification expectations. Runtime tests pending; native Windows pipe recovery, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.232 release execution outcome consistency
Reject malformed execution outcomes and contradictory passed statuses without a genuine integer zero exit code; preserve independent native and grasp audits. Four orchestration regressions added; runtime execution pending. Native Windows pipe recovery, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.231 release job I/O isolation
Record job-level OSError (including log-open failures) as a nonpassing execution outcome and continue independent release jobs and audits. Add orchestration regression; runtime execution pending. Native Windows pipe recovery, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.230 release evidence missing-field handling
Handle missing-field KeyError from full-regression evidence inspection without aborting independent native and grasp audits. Extend orchestration regression and assert independent performance gates remain available. Runtime execution pending; native Windows pipe recovery, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.229 release regression evidence recursion handling
Reject recursion failures from the full-regression evidence inspector without aborting release orchestration; retain the failed regression gate and independent native/grasp audits. Add an orchestration regression; execution pending. Native Windows pipe validation, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.228 JUnit binary requirement container rejection
Reject memoryview requirement containers, including empty binary views that would otherwise silently disable identity qualification. Add empty and nonempty regressions; execution pending. Native Windows pipe validation, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.227 JUnit requirement source I/O failure
Reject required-case iterators that raise OSError, including after yielding a partial requirement list, rather than aborting integrated evidence qualification. Extend the iterator regression; execution pending. Native Windows pipe validation, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.226 JUnit requirement iterator failure
Reject required-case iterators that fail with ValueError or RuntimeError instead of propagating an exception from evidence qualification. Add two parameterized regressions; execution pending. Existing gates and dimension-aware interfaces unchanged. Native Windows pipe validation, sampling parity and integrated acceptance remain pending.

## v0.99.225 JUnit missing ancestor classification
Treat a report path beneath a regular file as missing evidence, including POSIX ENOTDIR, rather than malformed XML. Add a filesystem regression; execution pending. Both missing and invalid remain nonpassing. Native Windows pipe validation, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.224 JUnit path stat classification
Use one explicit stat call to distinguish missing reports from malformed or inaccessible paths and reject nonregular files before parsing. Add malformed NUL path and missing nested path regressions; execution pending. Native Windows pipe validation, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.223 nested JUnit aggregation
Aggregate nested JUnit suite counts bottom-up without repeated descendant scans; preserve declared-count and outcome gates. Three regression cases added; execution pending. Native Windows pipe validation, sampling parity and integrated acceptance remain pending. Existing dimension-aware interfaces unchanged.

## v0.99.222 nonregular JUnit evidence paths
Reject existing nonregular report paths before XML parsing, avoiding blocking on a FIFO; preserve missing-file status. Directory and POSIX FIFO regressions added; execution pending. Native Windows pipe validation, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.221 invalid JUnit report path
Reject unsupported report path types as invalid evidence rather than raising TypeError. Three regression cases added; execution pending. Native Windows pipe validation, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.220 JUnit identity counting
Count testcase identities once rather than rescanning all cases for each required identity; preserve exact uniqueness across nested suites. Two regression cases added; execution pending. Native Windows pipe validation, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.219 duplicate JUnit requirement identities
Reject duplicate required testcase identities as malformed qualification configuration; retain distinct multi-case qualification. Two regression cases added; execution pending. Native Windows pipe validation, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.218 malformed empty JUnit requirement containers
Reject string, bytes and mapping requirement containers before iteration, preventing empty malformed containers from silently disabling required identity qualification. Six regression cases added; execution pending. Native Windows pipe validation, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.217 malformed JUnit requirement collection
Reject non-iterable required JUnit testcase collections as invalid evidence instead of raising TypeError. Three regression cases added; execution pending. Native Windows pipe validation, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.216 required JUnit identity input validation
Reject malformed or blank required JUnit testcase identity pairs before qualification, preventing anonymous testcase evidence from satisfying an invalid requirement. Four regression cases added; execution pending. Native Windows pipe validation, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.215 ambiguous JUnit identity rejection
Reject namespaced JUnit testcase identity attributes that conflict with unqualified identities; add two regression cases. Local and native execution pending; sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.214 native mount test identity qualification
Require exact unique JUnit testcase identity in a dedicated Windows pipe saturation regression gate; preserve aggregate backlog and archive dedicated evidence. Six identity regression cases added; local and native execution pending. Sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.213 Windows mount regression integration
Include the mount regression suite in the existing Windows native targeted backlog and add a configuration regression requiring the mount suite and JUnit output in the same pytest invocation. Tests pending; native Windows pipe validation, sampling parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.212 mount encoder runtime preflight
Reject Windows Python older than 3.12 before native model setup, after invalidating stale evidence. Add three runtime compatibility cases and one entry-point ordering regression. Tests pending; native Windows pipe validation, parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.211 legacy Windows mount pipe fail-closed
Reject raw Windows encoder transmission on Python older than 3.12 rather than enter an uninterruptible synchronous write. Add a mocked dispatch regression; execution pending. Legacy Windows encoding is unsupported, not repaired; native Windows validation, parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.210 Windows mount pipe saturation
Use descriptor-level nonblocking Windows writes and treat zero-byte progress as temporary pipe saturation. Add native Windows anonymous-pipe saturation/recovery coverage and mocked zero-progress polling coverage; execution pending. Older Python synchronous fallback, native parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.209 Windows nonblocking mount encoder
Use nonblocking raw pipe polling on Windows Python 3.12+ with the original frame deadline and blocking-mode restoration. Add two synthetic polling regressions; execution pending. Native Windows pipe behavior and older Python synchronous fallback remain unqualified; native parity and integrated acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.208 direct mount encoder timeout validation
Validate finite positive timeout budgets at the direct synchronous encoder entry point as well as the pipe wrapper, preventing NaN or infinite deadlines from bypassing deadline checks. Five direct-call regression cases added; execution pending. Windows blocked writes remain unresolved; native parity and integrated acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.207 mount encoder timeout contract
Reject invalid timeout budgets before transmission and propagate the requested timeout to the synchronous fallback. Five synthetic regression cases added; execution pending. Windows blocked writes remain unresolved; native parity and integrated acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.206 POSIX mount late readiness
Reject readiness returned at or after the original monotonic deadline before writing any frame bytes. Add a real-pipe regression with injected late readiness and blocking-mode restoration. Tests pending; Windows blocking writes, native parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.205 POSIX mount readiness interruption
Retry interrupted readiness polling within the original monotonic frame deadline; reject expired budgets without writing. Two real-pipe regression cases with injected readiness interruptions cover recovery and deadline expiry. Tests pending; Windows blocking writes, native parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.204 POSIX mount encoder pipe deadline
Use nonblocking POSIX raw pipe writes with readiness polling and a monotonic deadline; restore the original blocking mode on exit. Add real-pipe success and saturation regressions. Tests pending; Windows blocking writes, native parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.203 mount encoder byte accounting
Normalize contiguous encoder payloads to byte views before counting partial writes; reject noncontiguous views before transmission. Two mocked regression cases added; execution pending. Blocking raw writes, native parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.202 empty mount encoder frame
Reject empty encoder frame payloads before any pipe write, preventing a missing rendered frame from being silently accepted. Add a mocked regression; execution pending. Blocking raw writes, native parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.201 mount encoder frame deadline
Reject encoder frame writes returning after a 30-second monotonic per-frame deadline, including partial and complete late writes; add two mocked regression cases. This detects late returns but cannot interrupt a blocked raw write. Tests pending; native parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.200 mount encoder reap timeout
Report a distinct failure when bounded post-kill reaping times out, preserving the underlying timeout cause and rejecting evidence. Add a mocked double-timeout regression. Tests pending; blocking raw writes, native parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.199 mount encoder exit race
Reap the encoder after a shutdown timeout even if it exits before the kill request; retain timeout rejection. Add a mocked exit-race regression. Tests pending; blocking raw writes, native parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.198 interrupted mount encoder writes
Retry one consecutive interrupted raw encoder write without advancing the frame offset; propagate repeated interruptions. Two mocked regressions cover interruption after partial progress and repeated interruption. Tests pending; blocking raw writes and integrated native acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.197 mount encoder partial-write recovery
Complete valid partial unbuffered encoder writes without duplicating bytes; reject invalid counts and zero progress. Eight mocked regression scenarios cover complete, partial and invalid writes. Tests pending; blocking raw writes, native parity and integrated acceptance remain pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.196 unbuffered mount encoder input
Use unbuffered encoder stdin so stream closure does not flush queued Python buffer data and frame write counts reflect raw pipe writes. Extend mocked publication regression to require unbuffered pipe setup. Blocking raw writes remain unresolved; tests pending, native parity and integrated acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.195 mount encoder frame integrity
Reject short or missing raw encoder frame write counts before evidence publication; add four synthetic regression cases. Tests pending; native parity and integrated acceptance pending. Blocking stream operations remain unresolved. Existing gates and dimension-aware interfaces unchanged.

## v0.99.194 bounded mount encoder shutdown
Bound mount encoder shutdown wait to 30 seconds; kill and attempt bounded reaping on timeout, rejecting evidence. Mocked normal and timeout publication regressions added. Tests pending; native parity and integrated acceptance pending. Stream writes and closure may still block. Existing gates and dimension-aware interfaces unchanged.

## v0.99.193 mount encoder shutdown cleanup
Attempt stream closure and encoder wait even if renderer shutdown raises; attempt wait even if stream closure raises. Two mocked failure regressions added. Tests pending; native parity and integrated acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.192 mount encoder startup cleanup
Close the native renderer if encoder startup raises and defer renderer creation until staging exists. Add mocked encoder startup failure regression checking renderer closure and absent qualification evidence. Tests pending; native parity and integrated acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.191 mount evidence failure cleanup
Remove known mount CSV, MP4 and summary outputs if evidence publication raises, preserving unrelated files and existing qualification gates. Extend injected summary-write failure regression to require raw artifact cleanup. Tests pending; native parity and integrated acceptance pending.

## v0.99.190 atomic mount summary publication
Stage the mount qualification summary on the destination filesystem and atomically replace the final marker only after a complete write. Add mocked success and partial-write failure regressions with staging cleanup. Tests pending; native parity and integrated acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.189 mount stale raw evidence invalidation
Invalidate only the known mount CSV and MP4 output paths along with the previous summary before model setup. Extend mocked repeated-run regression to seed stale raw artifacts, verify fresh video on success and preserve unrelated files. Tests pending; native parity and integrated acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.188 mount stale summary invalidation
Invalidate the previous mount qualification summary before model setup so a failed rerun cannot retain a stale success marker. Extend mocked entry-point coverage to pre-existing summaries for both qualification outcomes. Raw prior artifacts may remain; consumers must require a fresh summary. Tests pending; native parity and integrated acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.187 mount media qualification gate
Stage native mount MP4 in a temporary directory and publish only after successful encoding and positive contact qualification. Mocked entry-point regression covers success and failure, including staging cleanup. Tests pending; existing gates and dimension-aware interfaces unchanged. Native parity and integrated release acceptance pending. Prior-run stale evidence remains a separate issue.

## v0.99.186 mount evidence publication gate
Validate the positive native mount control before publishing CSV and summary evidence, rather than after publication. Add a mocked main-entry regression for failed qualification. Existing gates and dimension-aware interfaces unchanged. Tests pending; native parity and integrated release acceptance pending.

## v0.99.185 contact qualification timestamp ordering
Require positive, strictly increasing contact-control timestamps before evaluating either force outcome; add ten synthetic regression cases and align the existing valid fixture. Tests pending; existing gates and dimension-aware interfaces unchanged. Integrated native matrix and release acceptance pending.

## v0.99.184 contact count qualification consistency
Reject negative or fractional contact counts and positive force without any recorded contact before evaluating qualification. Six synthetic regression cases added; existing force-control fixture aligned with contact counts. Tests pending; native parity and integrated release acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.183 contact qualification evidence integrity
Reject empty or malformed contact-control samples and nonfinite or negative force telemetry before evaluating positive/negative qualification, preventing invalid evidence from passing either gate. Eleven synthetic regression cases added. Tests pending; native parity and integrated release acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.182 native contact control qualification
Require expected positive or negative force outcomes in both native sampling parity modes, reusing the existing positive demonstration gate. Four synthetic control cases added. Tests pending; native parity and integrated release acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.181 mount controller command integrity
Validate raw robot controller commands before actuator clipping so nonfinite dynamics cannot be hidden by saturation. Five mocked integration cases cover NaN, both infinities and finite saturation in both directions. Tests pending; native sampling parity and integrated release acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.180 mount IK integration integrity
Reject nonfinite robot IK targets before controller arithmetic or native physics stepping, preventing clipping from concealing infinite commands. Three mocked regression cases cover NaN and both infinities. Tests pending; native sampling parity and integrated release acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.179 mount simulation clock integrity
Validate native simulation clock against the expected timestep at every physics step and record actual simulation time. Three mocked regression cases cover stalled, correct and double-speed clocks. Tests pending; native parity and integrated acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.178 complete mount observation intervals
Reject truncated decimated trajectories whose trailing physics steps have no corresponding observation interval. Three mocked regression cases cover incomplete and complete intervals. Execution pending; native parity and integrated release acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.177 mount offset validation
Reject nonfinite or incorrectly shaped Cartesian mount offsets before model generation, preventing scalar broadcasting and malformed synthetic obstacle geometry. Six mocked regression cases added; execution pending. Existing native positive/negative controls, gates and dimension-aware interfaces unchanged. Native sampling parity and integrated release acceptance pending.

## v0.99.176 mount frame callback parity
Honor supplied callable frame observers even when falsey, preserving every-twentieth-step rendering cadence in dense and decimated measurement modes. Two mocked regression cases added; execution pending. Native parity and integrated release acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.175 mount timestamp origin
Require a positive initial post-step trajectory timestamp, including unsampled rows; reject zero and negative origins even when ordering is otherwise valid. Three mocked regression cases. Tests pending; native parity and integrated release acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.174 mount trajectory layout validation
Reject malformed trajectory column layouts before telemetry indexing, retaining the eight-column dimension-aware contract. Four mocked regression cases cover malformed and valid layouts. Tests pending; native parity and integrated release acceptance pending.

## v0.99.173 mount trajectory position integrity
Validate finite desired and measured Cartesian trajectory positions at the measurement boundary, including unsampled rows. Twelve mocked regression cases cover nonfinite values and finite controls. Tests pending; existing gates and dimension-aware interfaces unchanged. Integrated native matrix and release acceptance pending.

## v0.99.172 full trajectory timestamp ordering
Reject nonfinite, duplicate or decreasing trajectory timestamps, including unsampled rows in decimated mode. Five mocked regression cases include a valid control. Tests pending; existing gates and dimension-aware interfaces unchanged. Integrated native matrix and release acceptance pending.

## v0.99.171 full trajectory contact count validity
Validate total contact counts on every trajectory row, including unsampled rows in decimated mode; retain sampled surrogate subset comparison. Six mocked regression cases added. Tests pending; existing gates and dimension-aware interfaces unchanged. Integrated native matrix and release acceptance pending.

## v0.99.170 mount total contact count validity
Reject nonfinite, negative or fractional total trajectory contact counts at sampled rows before checking surrogate count consistency. Twelve mocked cases cover both sampling modes, including valid zero and positive counts. Tests pending; existing gates and dimension-aware interfaces unchanged. Integrated native matrix and release acceptance pending.

## v0.99.169 mount contact count consistency
Reject surrogate contact counts exceeding the corresponding total trajectory contact count in both sampling modes. Six mocked regression cases cover impossible, equal and subset counts; update normal-force fixture. Tests pending; existing gates and dimension-aware interfaces unchanged. Integrated native matrix and release acceptance pending.

## v0.99.168 native mount sampling parity
Use one observation stride for contact count and timestamp alignment. Add native positive and negative control regressions comparing full trajectories and every twentieth physics-rate contact sample against decimated telemetry. Execution pending; prior native evidence does not qualify this version. Existing gates and dimension-aware interfaces unchanged; integrated native matrix and release acceptance pending.

## v0.99.167 contact telemetry time alignment
Validate contact sample timestamps against the corresponding trajectory rows in both sampling modes, with absolute tolerance 1e-9 s for floating-point accumulation. Four mocked regression cases cover aligned and shifted timestamps; update the existing normal-force fixture. Tests pending; prior v0.99.45 isolated synthetic audit evidence (33 passed) is not native physics qualification. Existing gates and dimension-aware interfaces unchanged. Integrated native matrix and release acceptance pending.

## v0.99.166 contact telemetry completeness
Reject partial or excess contact observations relative to trajectory length and sampling stride in both native sampling modes. Add two mocked partial-observation regressions. Tests pending; existing gates and dimension-aware interfaces unchanged. Integrated native matrix and release acceptance pending.

## v0.99.165 initial mount trajectory origin
Reject nonfinite initial needle-tip coordinates before trajectory generation or IK in the native mount simulation. Three mocked regression cases added; execution pending. Existing gates and dimension-aware interfaces unchanged. Integrated native matrix and release acceptance pending.

## v0.99.164 finite contact model origin
Reject nonfinite needle tip positions before constructing synthetic obstacle geometry. Three mocked regression cases added; execution pending. Existing gates and dimension-aware interfaces unchanged. Integrated native matrix and release acceptance pending.

## v0.99.163 mount timestep validation
Reject nonfinite or nonpositive native mount timestep before simulation initialization; reuse the validated timestep for reference timestamps. Four mocked regression cases added and existing missing-site fixture updated. Tests pending; integrated native matrix and release acceptance pending. Existing gates and dimension-aware interfaces unchanged.

## v0.99.162 observation stride validation
Reject invalid observation strides before native mount initialization; zero, negative, boolean and fractional strides cannot silently suppress or distort telemetry. Four parameterized regression cases added. Existing gates and dimension-aware interfaces unchanged. Tests pending; integrated native matrix and release acceptance pending.

## v0.99.161 contact model tip identity
Reject missing needle tip site during contact-model construction before indexing site positions or placing the synthetic obstacle. Add a mocked regression. Existing gates and dimension-aware interfaces unchanged. Tests pending; prior v0.99.45 isolated synthetic audit evidence (33 passed) is not native physics validation. Integrated native matrix and release acceptance pending.

## v0.99.160 needle tip identity
Reject a missing needle tip site before indexing the native mount simulation site array; MuJoCo returns -1 for missing names, which otherwise selects the last site. Add a mocked regression. Existing gates and dimension-aware interfaces unchanged. Tests pending; prior v0.99.45 isolated synthetic audit evidence (33 passed) is not native physics validation. Integrated native matrix and release acceptance pending.

## v0.99.159 missing contact samples
Reject empty needle contact telemetry when the simulation observer never runs; an empty array must not pass the finite-value check. Add a mocked missing-observer regression. Existing gates and dimension-aware interfaces unchanged. Tests pending; prior v0.99.45 isolated synthetic audit evidence (33 passed) is not native physics validation. Integrated native matrix and release acceptance pending.

## v0.99.158 contact geometry identity
Reject missing contact surrogate geometry before simulation telemetry collection, preventing a missing MuJoCo geometry ID from being interpreted as a valid no-contact control. Add mocked regression ensuring the simulation is not started. Existing gates and dimension-aware interfaces unchanged. Tests pending; prior v0.99.45 isolated synthetic audit evidence (33 passed) is not native physics validation. Integrated native matrix and release acceptance pending.

## v0.99.157 raw contact force validation
Reject nonfinite raw normal force before clipping in needle mount telemetry; Python max can otherwise mask NaN or negative infinity. Add five mocked observer regressions covering nonfinite rejection and finite clipping. Existing gates and dimension-aware interfaces unchanged. Tests pending; prior v0.99.45 isolated synthetic audit evidence (33 passed) is not native physics validation. Integrated native matrix and release acceptance pending.

## v0.99.156 needle timestep representation
Require a real numeric scalar physics timestep before needle audit arithmetic; reject boolean, string, complex and nonscalar inputs with deterministic diagnostics. Add five rejection cases and a NumPy scalar positive regression. Existing gates and dimension-aware interfaces unchanged. Tests pending; prior v0.99.45 isolated synthetic audit evidence (33 passed) is not native physics validation. Integrated native matrix and release acceptance pending.

## v0.99.155 contact trace numeric representation
Normalize real numeric contact traces to float64 before arithmetic to prevent signed minimum displacement overflow; reject complex and nonnumeric trace dtypes. Add synthetic signed-integer and complex regressions. Existing qualification gates and dimension-aware interfaces unchanged. Tests pending; prior v0.99.45 isolated synthetic audit evidence (33 passed) is not native physics validation. Integrated native matrix and release acceptance pending.

## v0.99.154 timestamp arithmetic
Convert timestamp samples to floating point before differencing to prevent unsigned integer wraparound from masking reversed time. Add rejection and positive synthetic regressions. Existing gates and dimension-aware interfaces unchanged. Tests pending; prior v0.99.45 isolated synthetic audit evidence (33 passed) is not native physics validation. Integrated native matrix and release acceptance pending.

## v0.99.153 small timestep consistency
Cap absolute needle timestamp tolerance relative to the registered timestep so small positive but inconsistent intervals cannot pass. Add two rejection cases and one positive synthetic regression. Existing qualification gates and dimension-aware interfaces unchanged. Tests pending; prior v0.99.45 isolated synthetic audit evidence (33 passed) is not native physics validation. Integrated native matrix and release acceptance pending.

## v0.99.152 strictly advancing needle timestamps
Reject duplicate or decreasing physics-rate needle timestamps even when absolute timestep tolerance would mask them; add two synthetic regressions. Existing gates and dimension-aware interfaces unchanged. Tests pending; prior v0.99.45 isolated synthetic audit evidence (33 passed) is not native physics validation. Integrated native matrix and release acceptance pending.

## v0.99.151 finite contact duration
Reject nonfinite derived contact duration in the physics-rate needle audit; add a synthetic overflow regression. Existing gates and interfaces unchanged. Tests pending; prior v0.99.45 isolated synthetic audit evidence (33 passed) is not native physics validation. Integrated native matrix and release acceptance pending.

## v0.99.150 finite derived needle metrics
Reject nonfinite derived needle force integral and spring load, scaling force samples before summation to avoid premature overflow. Add synthetic overflow regressions. Existing gates and interfaces unchanged. Tests pending; prior v0.99.45 isolated synthetic audit evidence (33 passed) is not native physics validation. Integrated native matrix and release acceptance pending.

## v0.99.149 needle force trace consistency
Reject negative or fractional contact counts and positive normal force with zero contacts in the physics-rate needle force audit; add synthetic regressions. Existing gates and interfaces unchanged. Tests pending; prior v0.99.45 isolated synthetic audit evidence (33 passed) is not native physics validation. Integrated native matrix and release acceptance pending.

## v0.99.148 grasp evidence CSV strictness
Reject malformed CSV quoting in the free-needle contact evidence auditor and handle parser errors at its CLI boundary. Add a synthetic malformed-quote regression. Existing qualification gates unchanged. Tests pending; prior v0.99.45 isolated native-audit synthetic evidence (33 passed) is not physical validation. Integrated native matrix and release acceptance pending.

## v0.99.147 telemetry integrity diagnostics
Localize telemetry digest mismatches consistently with trace read failures; update parameterized tampering regression expectations for raw and combined traces. Gates unchanged. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending.

## v0.99.146 model integrity diagnostic
Localize model hash mismatch diagnostics consistently with model read failures; add synthetic case and sweep regression for tampered model evidence. Existing gates unchanged. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending.

## v0.99.145 bounded evidence hashing
Stream native evidence SHA-256 in bounded 64 KiB chunks instead of loading entire evidence files into memory. Add empty, exact-boundary and multi-chunk digest regressions; digest semantics and release gates unchanged. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending.

## v0.99.144 raw trace regression alignment
Align legacy raw trace sweep regression assertions with contextual trace diagnostics; reuse the validated feedback-hold Boolean when accumulating metrics. Regression execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending; gates unchanged.

## v0.99.143 raw feedback hold diagnostic
Localize prohibited raw-mode feedback hold diagnostics with trace identity and add a synthetic sweep regression for fail-closed aggregation. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending; gates unchanged.

## v0.99.142 CSV diagnostic regression alignment
Consolidate equivalent trace exception localization handlers and align malformed CSV regressions with contextual ValueError, original csv.Error cause and sweep diagnostic. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending; gates unchanged.

## v0.99.141 contact count regression alignment
Align long contact-count regression expectations with canonical integer validation; explicitly distinguish malformed counts from canonical zero with positive force. Simplify zero-contact check after canonical validation. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending; gates unchanged.

## v0.99.140 canonical native contact counts
Reject noncanonical contact counts with leading zeros in native trace evidence, matching integer CSV producer output. Add synthetic regression coverage for canonical and noncanonical counts. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Existing gates and dimension-aware interfaces retained; integrated native matrix and release acceptance pending.

## v0.99.139 initial native speed consistency
Audit first native speed sample against the registered task origin, closing the initial-sample consistency gap. Update synthetic fixtures and add valid/invalid first-sample regression parameters. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Existing gates and dimension-aware interfaces retained; integrated native matrix and release acceptance pending.

## v0.99.138 raw trace I/O localization
Raw trace hash/read, CSV and overflow failures now retain trace identity and original cause, symmetric with combined mode. Two synthetic I/O regression cases added; execution pending. Gates unchanged. Prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending.

## v0.99.137 raw trace validation localization
Raw trace validation ValueErrors now identify the raw trace and preserve the original cause; synthetic case/sweep regression checks fail-closed aggregation. Other exception types and gates unchanged. Regression execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending.

## v0.99.136 combined trace numeric overflow localization
Combined trace numeric overflow now retains trace identity and original exception; synthetic case/sweep regression checks fail-closed aggregation. Raw behavior and gates unchanged. Regression execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending.

## v0.99.135 summary hook failure localization
Summary parser hook failures (duplicate keys and nonfinite numbers) now retain evidence identity and original exceptions. Three synthetic case/sweep regression parameters added; execution pending. Existing gates unchanged. Prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending.

## v0.99.134 nested summary parser failure localization
Excessively nested summary JSON now retains the summary evidence identifier and original recursion exception; synthetic case/sweep regression checks fail-closed aggregation. Existing gates unchanged. Regression execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending.

## v0.99.133 malformed summary JSON localization
Malformed summary JSON now retains the summary evidence identifier and original parser exception; synthetic case/sweep regression checks fail-closed aggregation. Existing semantic diagnostics and gates unchanged. Regression execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending.

## v0.99.132 summary encoding failure localization
Invalid UTF-8 summary evidence now retains the summary identifier and original decoding exception; add a synthetic case/sweep regression for fail-closed aggregation. Gates unchanged. Regression execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending.

## v0.99.131 summary evidence read failure localization
Summary evidence read failures now carry an explicit evidence identifier; synthetic case/sweep regression checks fail-closed aggregation. Gates unchanged. Regression execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending.

## v0.99.130 model evidence read failure localization
Model digest read failures now identify model evidence; synthetic case/sweep regression checks fail-closed aggregation. Gates unchanged. Regression execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending.

## v0.99.129 combined telemetry hash read failure localization
Combined telemetry digest read failures retain trace identity before parsing; add synthetic case/sweep regression for fail-closed aggregation. Raw behavior and gates unchanged. Regression execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending.

## v0.99.128 combined trace read failure localization
Combined trace read failures after hash verification now retain trace identity; synthetic case/sweep regression checks fail-closed aggregation. Regression execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending; gates unchanged.

## v0.99.127 combined CSV failure localization
Combined-mode malformed CSV parser failures now retain trace identity, with a hash-consistent synthetic case/sweep regression. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix and release acceptance pending; gates unchanged.

## v0.99.126 combined native trace failure localization
Identify combined-mode trace validation failures while preserving original row diagnostics and raw-mode diagnostic compatibility. Add two hash-consistent synthetic case and sweep regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; thresholds and gates unchanged.

## v0.99.125 native feedback hold failure localization
Report one-based telemetry sample rows for all five feedback-hold rejection paths and strengthen existing synthetic regression assertions. Thresholds and gates unchanged. Regression execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending.

## v0.99.124 native trace hold validation mode integrity
Require explicit Boolean validate_hold before reading telemetry, preventing implicit truthiness from selecting feedback hold checks. Add four synthetic regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.123 native sweep audit mode integrity
Reject non-Boolean audit_only arguments before any output creation or evidence audit, preventing truthy values from silently bypassing native production. Add four synthetic regression cases. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.122 native producer import abort isolation
Extend the producer SystemExit boundary to include module import, preventing import-time aborts from terminating the registered matrix. Add a synthetic regression checking all three scenarios and no evidence audit. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.121 native producer abort isolation
Convert producer SystemExit (including zero) into structured incomplete scenario results without auditing aborted output; continue the registered matrix. Add two synthetic regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.120 native producer exit status integrity
Require an actual integer zero producer exit status before auditing scenario evidence; reject Boolean and floating-point zero statuses. Add synthetic sweep regressions proving audit is not reached for invalid statuses. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.119 native sweep dependency failure reporting
Move native producer import inside the per-scenario failure boundary so unavailable dependencies produce structured incomplete results for every registered scenario instead of aborting the sweep. Add a synthetic missing-module regression. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.118 native physical trace record integrity
Reject silently skipped blank CSV records, including trailing blank records, so the registered telemetry has exactly one physical line per sample. Add two hash-consistent case and aggregate rejection regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.117 native telemetry hash failure attribution
Identify the raw or combined trace responsible for a hash mismatch; add two synthetic case and aggregate rejection regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.116 native paired dropout evidence diagnostics
Report the first differing row in independently valid raw and combined dropout masks; add a synthetic regression with recomputed hash and metrics to exercise case and aggregate rejection. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.115 native summary nonnegative metric integrity
Reject negative claimed force, tension, RMSE or speed metrics even within numerical comparison tolerance. Add three synthetic case and aggregate rejection regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.114 native command consistency diagnostics
Identify the first data row where a command changes within a tick; add a hash-consistent case and aggregate rejection regression. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.113 native dropout diagnostics
Identify the first mismatched data row for forced dropout, within-tick dropout changes or nonzero dropout commands. Add hash-consistent synthetic case and sweep regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.112 native phase and command diagnostics
Identify the data row for analytical tension outside registered phases or excessive command speed; add two hash-consistent synthetic case and sweep regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.111 native position consistency diagnostics
Report the data row for clearance or actual-speed inconsistency; add two hash-consistent synthetic case and sweep regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.110 native mount displacement norm validation
Reject negative mount displacement in native telemetry, including hash-consistent synthetic case and sweep regression evidence. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, existing gates and dimension-aware interfaces retained.

## v0.99.109 native reaction and norm diagnostics
Identify the data row containing negative measured reactions or norms, or positive reaction with zero contacts. Add three hash-consistent synthetic case and sweep regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.108 native contact count zero check
Avoid converting arbitrary-length digit-only contact counts to integers when checking positive reaction consistency; preserve zero-count rejection and avoid interpreter-dependent integer conversion failures. Add synthetic trace regression coverage for long zero-padded counts. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.107 native discrete telemetry diagnostics
Identify the data row containing invalid Boolean flags or contact counts; add three hash-consistent synthetic case and sweep regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.106 native sequence mismatch diagnostics
Identify the data row containing an invalid tick, substep or phase; add three hash-consistent synthetic case and sweep regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.105 native clock mismatch diagnostics
Identify the data row containing an invalid registered simulation timestamp; add two hash-consistent synthetic case and sweep regressions for repeated and shifted timestamps. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.104 native ragged telemetry diagnostics
Identify the data row containing extra or missing CSV columns; two hash-consistent synthetic regressions exercise case and aggregate rejection. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.103 native nonfinite telemetry diagnostics
Report the row of nonfinite numeric trace evidence, with three hash-consistent synthetic case and sweep regressions covering NaN and signed infinity. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.102 native numeric telemetry diagnostics
Reject malformed numeric CSV samples with a contextual row diagnostic, including hash-consistent malformed evidence; add three synthetic case and sweep regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.101 native scenario protocol validation
Require string scenario identifiers at trace and case audit entry points before evidence access; five synthetic invalid-scenario regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.100 native audit protocol type validation
Reject non-string source revision identifiers consistently at both audit entry points before reading evidence or running simulations. Four parameterized synthetic regressions cover null, integer, bytes and uppercase revision identifiers; execution pending. Prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Integrated native matrix, full regression and manual acceptance remain pending. Frozen v0.30.0 baseline, gates and dimension-aware interfaces retained.

## v0.99.99 native evidence hash format
Require canonical lowercase 64-character SHA-256 evidence hashes before file comparison; add four synthetic malformed-hash regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.98 native missing evidence diagnostics
Explicitly reject missing protocol fields, per-mode telemetry hashes and recomputed metric claims with contextual diagnostics; add six synthetic case and sweep regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.97 native summary section integrity
Require object-valued telemetry hashes, metrics and per-mode metric sections before auditing; add four synthetic malformed-section regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.96 native summary root integrity
Require native summary JSON to be an object before accessing protocol fields, with explicit diagnostic and four synthetic malformed-root regressions. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.95 native actual speed consistency
Independently compare reported actual speed against consecutive Cartesian positions and the registered 2 ms timestep, excluding the first sample without a preceding position. Add two synthetic rejection and positive-control cases. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.94 native tick-boundary advance inhibition
Reject combined-mode positive Z advance at a controller tick boundary when the preceding physics sample reaches the registered 0.10 N force limit, matching producer inhibition. Add four synthetic rejection and positive-control cases. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.93 native feedback hold trigger consistency
Independently require combined-mode positive advance to latch feedback hold exactly when the preceding physics sample reaches the registered 0.10 N limit within a controller tick. Add four synthetic rejection and positive-control cases and refine the latch regression. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.92 native first-substep hold integrity
Reject combined feedback hold at the first physics substep: the producer inhibits positive advance before entering the substep loop when force is already at the limit. Add a synthetic case and sweep regression and keep prior hold regressions focused on later substeps. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.91 native combined feedback hold consistency
Require positive z command for combined-mode feedback hold and enforce its latch through the remaining physics substeps of a controller tick, matching the native producer. Add two synthetic case and sweep regressions; execution pending. Prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.90 native controller command consistency
Require identical Cartesian command components across physics substeps of each controller tick, matching the native producer's held command. Add synthetic rejection and positive-control regressions; execution pending. Prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.89 reject raw-mode feedback hold
Reject native raw-mode evidence containing feedback hold samples, even when hashes and recomputed metrics agree, because the producer enables feedback hold only in combined mode. Add a synthetic case and sweep regression; execution pending. Prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.88 audit analytical tension phase consistency
Require zero analytical suture tension outside pull/release phases, matching the native producer protocol. Add a synthetic contact-phase rejection regression; execution pending. Prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.87 strict native CSV parsing
Require strict CSV quoting in native trace audits and isolate CSV parser errors per scenario, retaining independent diagnostics and fail-closed aggregate qualification. Add malformed quoting and field-limit isolation regressions; execution pending. Prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.86 reject nonfinite native summary numbers
Reject nonfinite native summary JSON values, including nonstandard constants and exponent overflow, even in unconsumed metadata. Add five synthetic regression cases; execution pending. Prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.85 reject duplicate native summary keys
Reject duplicate native summary JSON object keys at any nesting depth before protocol or metric validation. Add two synthetic regression cases for duplicate seed and nested metric keys; execution pending. Prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.84 isolate recursive native case evidence
Preserve independent scenario diagnostics when nested evidence exhausts recursion during native auditing. Add a synthetic orchestration regression; execution pending. Prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.83 isolate native case arithmetic overflow
Preserve independent scenario diagnostics when native execution or auditing raises OverflowError; the affected case and aggregate qualification fail closed. Add a synthetic orchestration regression; execution pending. Prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.82 native metric overflow isolation
Reject oversized integer claims that overflow float conversion during native metric comparison as ordinary metric mismatches, preserving per-case sweep diagnostics. Add synthetic case and sweep regression; execution pending. Prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.81 native seed type integrity
Require a literal integer seed in native case evidence, rejecting numerically equal floating-point seeds and other noninteger representations. Add three synthetic regression cases; execution pending. Prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.80 numerically stable native trace RMSE
Scale finite tracking-error samples before squaring to avoid overflow and underflow in independently audited native trace RMSE. Add two synthetic extreme-magnitude regression cases; execution pending. Prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline, gates and dimension-aware interfaces retained.

## v0.99.79 retain integrated protocol diagnostics
Retain parsed integrated protocol evidence in the aggregate release report, including diagnostics from unsuccessful execution; malformed evidence remains null and cannot qualify. Extend orchestration assertions for valid, failed-execution and malformed evidence. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline and dimension-aware interfaces retained.

## v0.99.78 isolate grasp audit recursion failure
Treat grasp/contact audit recursion exhaustion as incomplete grasp evidence while retaining independent native diagnostics and existing release gates. Add a direct audit regression. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline and dimension-aware interfaces retained.

## v0.99.77 isolate native audit recursion failure
Treat native sweep audit recursion exhaustion as incomplete native evidence, retaining independent grasp diagnostics and existing release gates. Extend orchestration regression coverage. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline and dimension-aware interfaces retained.

## v0.99.76 isolate excessively nested integrated JSON
Treat JSON decoder recursion exhaustion as incomplete integrated evidence rather than aborting release validation. Add a deeply nested JSON regression. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline and dimension-aware interfaces retained.

## v0.99.75 reject overflowing integrated JSON numbers
Reject finite-syntax JSON numeric literals that overflow to positive or negative infinity during float conversion. Add two orchestration regressions preserving independent native and grasp diagnostics. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline and dimension-aware interfaces retained.

## v0.99.74 reject duplicate integrated JSON keys
Reject ambiguous duplicate object keys at any nesting depth in integrated evidence, including contradictory completion flags. Add an orchestration regression preserving independent native and grasp diagnostics. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline and dimension-aware interfaces retained.

## v0.99.73 reject nonfinite integrated JSON
Reject nonstandard NaN and Infinity tokens in integrated evidence before report serialization, preserving independent native and grasp diagnostics. Add orchestration regressions for all three nonfinite tokens. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline and dimension-aware interfaces retained.

## v0.99.72 regression evidence exception isolation
Treat JUnit audit TypeError and OverflowError as incomplete regression evidence instead of aborting the integrated release report. Add two orchestration regression cases. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline and dimension-aware interfaces retained.

## v0.99.71 grasp execution prerequisite
Require successful native grasp/contact execution before grasp sample performance qualification, retaining independent trace diagnostics. Strengthen the failed grasp execution orchestration regression. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline and dimension-aware interfaces retained.

## v0.99.70 native execution prerequisite
Require successful native sweep execution before sample performance qualification, even if independent audit evidence passes. Strengthen the failed-execution orchestration regression while retaining independent trace diagnostics. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline and dimension-aware interfaces retained.

## v0.99.69 native performance matched-model prerequisite
Require complete audited native cases and identical available model hashes before qualifying cross-scenario sample performance. Extend mismatched and missing model orchestration regressions while preserving independent trace diagnostics. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline and dimension-aware interfaces retained.

## v0.99.68 native performance audit prerequisites
Require positive aggregate trace and contact audit flags before native sample performance qualification, even when individual counters pass. Extend orchestration regressions for missing or false audit flags. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline and dimension-aware interfaces retained.

## v0.99.67 native contact flag consistency
Require independently derived per-scenario intended contact in addition to the aggregate native contact flag. Reject contradictory aggregate contact evidence while retaining trace and model diagnostics. Add two orchestration regression cases for raw and combined contact loss. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline and dimension-aware interfaces retained.

## v0.99.66 native controller inventory binding
Require exact registered controller modes and mapping-valued metrics in each audited native scenario before aggregate trace, matched-model and contact qualification. Add three orchestration regressions for missing, extra and malformed modes. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual acceptance remain pending; frozen baseline and dimension-aware interfaces retained.

## v0.99.65 native case inventory binding
Require the exact registered native scenario inventory and audited status for every case before accepting aggregate trace integrity, matched-model or contact flags. Add missing, extra and incomplete case orchestration assertions. Test execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual release acceptance remain pending; frozen baseline and dimension-aware interfaces retained.

## v0.99.64 native matched-model revision binding
Bind native matched-model qualification to the requested source SHA as well as identical model hashes. Extend missing and mismatched revision orchestration regressions. Test execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix, full regression and manual release acceptance remain pending; frozen baseline and dimension-aware interfaces retained.

## v0.99.63 native qualification revision binding
Bind native contact and sample performance release checks to the requested source revision, in addition to the existing trace integrity check. Extend two orchestration regressions to assert all three blockers for missing or mismatched revision labels. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix and full regression remain pending; frozen baseline, existing gates and dimension-aware interfaces retained.

## v0.99.62 native audit exception diagnostics
Preserve structured release diagnostics when native sweep auditing raises expected evidence exceptions (OSError, ValueError, KeyError, TypeError, OverflowError). Native trace, model, contact and sample qualification fail closed while independent grasp evidence remains available. Add five synthetic orchestration regression cases; execution pending. Prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix and full regression remain pending; frozen baseline, existing gates and dimension-aware interfaces unchanged.

## v0.99.61 unreadable regression evidence
Preserve structured release diagnostics when the JUnit inspector raises OSError or ValueError; full regression qualification fails closed. Add two orchestration regression cases; execution pending. Prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix and full regression remain pending; frozen baseline, existing gates and dimension-aware interfaces unchanged.

## v0.99.60 malformed full regression evidence
Reject null or list JUnit audit results without aborting integrated release reporting. Add two orchestration regression cases asserting the full regression blocker. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix and full regression remain pending; frozen baseline, existing gates and dimension-aware interfaces retained.

## v0.99.59 incomplete native evidence handling
Require native release orchestration to retain a structured failed report when audited case entries, model files or aggregate flags are missing, or the audit report is null. Add four orchestration regression cases. Tests pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Native matrix and full regression remain pending; existing gates and frozen baseline retained.

## v0.99.58 native sweep revision binding
Require the independently audited native sweep report to identify the requested source SHA before the integrated trace integrity gate can pass. Add orchestration regression cases for missing and mismatched revision labels. Execution pending; prior v0.99.45 isolated synthetic audit evidence: 33 passed, not native physics. Existing gates, frozen baseline and dimension-aware interfaces retained. Native matrix and full regression remain pending.

## v0.99.57 exact native controller inventory
Require the metric controller inventory for every registered native scenario to match the registered modes exactly. Reject extra controller evidence while retaining per-scenario diagnostics. Add nine synthetic regression cases; execution pending. Prior v0.99.45 isolated audit evidence: 33 passed, not native physics. Existing gates, frozen baseline and dimension-aware interfaces retained. Native matrix and full regression remain pending.

## v0.99.56 exact native scenario inventory
Reject unexpected scenario entries in native performance qualification while retaining diagnostics for all registered scenarios. Add three synthetic regression cases; execution pending. Prior v0.99.45 isolated audit evidence: 33 passed, not native physics. Existing gates, frozen baseline and dimension-aware interfaces retained. Native matrix and full regression remain pending.

## v0.99.55 malformed native performance evidence
Normalize non-mapping report, case and metric containers to missing evidence in the native performance gate, preserving per-scenario diagnostics and rejecting malformed inputs instead of raising attribute errors. Add 18 synthetic regression cases; execution pending. Prior v0.99.45 isolated audit evidence: 33 passed, not native physics. Existing gates, frozen baseline and dimension-aware interfaces retained. Native matrix and full regression remain pending.

## v0.99.54 native challenge counter integrity
Require both raw challenge counters to be nonnegative literal integers before accepting either positive counter; reject malformed, missing, negative or Boolean companion evidence. Add five synthetic regression cases. Tests pending; prior v0.99.45 isolated audit evidence: 33 passed, not native physics. Existing gates, frozen baseline and model interfaces retained. Native matrix and full regression remain pending.

## v0.99.53 fail-closed grasp qualification details
Require all fourteen named grasp qualification checks to be literal true, with exact check schema and empty blockers, rather than trusting the aggregate flag alone. Add seven synthetic gate cases and update orchestration fixture. Tests pending; prior v0.99.45 isolated audit evidence: 33 passed, not native physics. No new native measurements; frozen baseline and existing gates/interfaces retained. Next execute native grasp matrix and full regression.

## v0.99.52 integrated native grasp/contact release validation
Execute the six-trajectory native grasp/contact matrix as a fourth release-validation job with its own timeout and explicit pinned base model path. Independently audit evidence after checkout verification; require successful execution, trace integrity and exploratory sample qualification in addition to all existing automated gates. Preserve manual physical grasp integration, video and release acceptance blockers. Add eleven synthetic regression cases covering orchestration failure, malformed qualification and missing evidence; execution pending. Prior v0.99.45 isolated audit evidence: 33 passed, not native physics. No new native measurements; frozen baseline and dimension-aware interfaces unchanged.

## v0.99.51 near open-grasp control qualification
Require the near open control to exercise at least 4 mm wrist transport, without bilateral closure, more than 10% bilateral carry/load contact, or more than 1 mm absolute needle transport. Retain existing simultaneous-contact and other checks. Add six synthetic regression cases; execution pending (no local test execution in this run). Prior v0.99.45 isolated audit evidence: 33 passed, not native physics. Frozen baseline, model interfaces and release gates unchanged. Native matrix, full regression and video remain pending.

## v0.99.50 near-contact grasp retention qualification
Require both near closed and limited trajectories to demonstrate bilateral closure and at least 90% bilateral contact during load, with peak load slip at most 2 mm, in addition to existing simultaneous contact checks. Reject transient contact without sustained retention. Six synthetic regression cases added; execution pending. Prior v0.99.45 isolated audit evidence: 33 passed; later tests pending. No native results, frozen baseline, model interface or existing release gate changes. Next execute native matrix and full regression.

## v0.99.49 sampled force qualification consistency
Require the limited near trajectory to satisfy both zero exceedance count and peak force at or below the same 0.1 N plus numerical tolerance threshold. Add three synthetic qualification cases covering inconsistent peak evidence, exact threshold and tolerance boundary. Tests pending; prior v0.99.45 isolated audit evidence 33 passed, not native physics. Existing checks, model interfaces and frozen baseline unchanged. Native matrix, full regression and video remain pending.

## v0.99.48 force-control negative qualification
Require the far limited trajectory to have zero guard activations, and require the raw near force challenge to have a peak above the sampled force threshold as well as positive exceedance count. Add two synthetic qualification regression cases; execution pending. Prior v0.99.45 isolated audit evidence: 33 passed; subsequent tests pending. No native results or changes to frozen baseline, model interfaces or existing release gates. Next execute native grasp/contact matrix and full regression.

## v0.99.47 exercised open-grasp negative control
Require at least 4 mm measured wrist transport and at most 10% bilateral carry/load contact in the far open-grasp negative control, in addition to existing closure and needle displacement criteria. Reject stationary or inadvertently gripping controls. Add five synthetic regression cases; execution pending. Prior v0.99.45 isolated audit evidence: 33 passed; v0.99.46 tests pending. No native evidence, model interface, frozen baseline or release gate changes. Native execution and full regression remain pending.

## v0.99.46 matched wrist and needle transport qualification
Strengthen the existing far closed/limited retention checks to require at least 4 mm measured wrist transport and at most 2 mm difference between wrist and needle axial transport. Reject stationary, reversed or mismatched wrist motion even if the claimed needle displacement and bilateral contact pass. Add four synthetic regression cases; execution pending in this run. Prior v0.99.45 evidence: 33 isolated synthetic audit tests passed; not native physics. Existing checks retained, frozen baseline and model interfaces unchanged. Native execution, full regression and video review remain pending.

## v0.99.45 independent grasp-contact trace and performance audit
Add a standalone independent CSV audit for six grasp-contact paths: exact schema, 1100-sample clock and phase schedule, applied load, finite nonnegative reaction/slip, guard flags, closure slip reference, summary metric recomputation, revision label and base/derived model and telemetry hashes. Require different near/far model hashes (hash consistency alone does not establish provenance or valid geometry). Add eleven exploratory qualification checks for far negative controls, closed/limited retention, simultaneous grasp/contact, raw force challenge, guard exercise, sampled limit and release. Proposed thresholds (90% bilateral carry/load, 4 mm transport, 2 mm maximum slip and 0.1 N force limit) are simulation research criteria only and not validated against native data. Keep existing release gates unchanged; audit reports release_ready=false. Register 33 new regression cases; actual local pytest of exact standalone module and test file: 33 passed in 2.56 s, synthetic CSV/JSON fixtures only. MuJoCo absent and Git direct network resolution failed; native physics, full regression and video pending. Run `python -m surgiguard.grasp_contact_audit EXISTING_OUTPUT --source-sha SHA` from matching checkout. Frozen baseline untouched. Next execute actual grasp/contact trajectories on a MuJoCo-capable host and investigate failed qualification checks; no new native data claimed.

## v0.99.44 articulated grasp and compliant-contact coupling
Extend the separate free-needle experiment to a selective-contact passive spring-mounted sphere (24 qpos, 23 dofs, 16 actuators) while preserving the original default layout and frozen model. Compare open, closed and measured-force-inhibited insertion under near and far surrogate conditions, with actual jaw normals, needle slip, concurrent bilateral grasp/contact, surrogate force impulse, peak displacement, exceedances and guard activation telemetry; export source-labelled model and CSV hashes. Six planned trajectories, 6600 planned physics samples, not executed. Register 18 new tests. Local isolated pytest using the pinned articulated grasp code/tests plus new module: 35 passed, 5 skipped in 0.15 s (15 new passing, 3 new native skips, 20 prior passing, 2 prior native skips). MuJoCo unavailable; structural/metric/guard tests do not establish compiled model, positive grasp/contact, native force performance or retention. A sampled insertion target hold is not a physical force guarantee. Run `python -m surgiguard.grasp_contact NEW_DIR --source-sha SHA` from matching checkout. Full native validation, release acceptance and video review remain pending; existing gates unchanged.

## v0.99.43 articulated free-needle transport experiment
Derive a separate native MJCF from the existing 16-axis robot with widened arm-A opposing pads and selective contact with a gravity-compensated free capsule (23 qpos, 22 dofs, 16 actuators). No weld or artificial attachment. Preserve source geometry and existing loaders. Implement matched open/closed controls with closure, smooth 8 mm insertion carry, 5 mN tangential load, and opening/retraction phases; measure jaw-specific contact normals, wrist-frame relative slip, actual needle and wrist transport and release. Export revision-labelled CSV and model/telemetry hashes; register 22 regression cases. Local isolated pytest 20 passed, 2 skipped in 0.17 s against structural fixtures and synthetic telemetry; source/test blob hashes verified. MuJoCo unavailable, so derived model compilation, positive grasp, transport and release have not been established. Planned 2200 physics samples, not executed. No coupled tissue or curved needle grasp claim. From matching checkout run `python -m surgiguard.articulated_grasp NEW_DIR --source-sha SHA`. Existing gates and frozen baseline unchanged; native execution, integrated contact/grasp coupling, full regression and video review remain pending.

## v0.99.42 integrated validation timeout budget
Prevent the release wrapper from prematurely terminating the integrated protocol at a single child-job timeout. Allocate its outer budget for two initial jobs plus each registered experiment, with 60 seconds of orchestration overhead; retain the original per-job timeout and other job budgets. Extend eight existing mocked orchestration cases to assert the budgets. Execution pending; prior v0.99.41 isolated 51 passing tests are historical only. No native results, gate changes or frozen baseline changes. Next execute the revision-scoped release runner on a MuJoCo-capable environment.

## v0.99.41 revision-scoped release validation runner
Add one local entry point for the full repository regression, existing integrated protocol and six-path native sweep, with fresh external outputs, isolated environment, before/after checkout verification, independent post-execution trace audit, exact integrated gate checks, matched model hashes, intended-phase contact in both controllers, raw challenge qualification and zero combined sampled force/boundary exceedances. Preserve all existing gates; no clinical or physical safety acceptance. Explicit manual blockers remain physical grasp integration, video review and release acceptance; release_ready remains false even if automated checks pass. Register 31 new tests. Isolated local pytest on the exact new runner/test files and pinned native_sweep source/test blobs: 51 passed in 1.44 s (31 new + 20 existing); orchestration uses mocked execution and audit outcomes, native audit tests use synthetic fixtures. MuJoCo unavailable and package installation failed; no real full regression, integrated protocol, native sweep, physical grasp or video execution claimed. From matching checkout run `python -m surgiguard.release_validation --repo-root . --output NEW_EXTERNAL_DIR --source-sha SHA`. Existing frozen baseline untouched; native contact and actual performance remain pending.

## v0.99.40 native scenario sweep and independent trace audit
Run all three registered native scenarios with matched raw/combined controllers, six planned paths and 21000 planned physics samples. Audit model and telemetry SHA-256, revision/seed/scenario, schema, exact phase and sample clock, finite values and reaction signs, dropout mask and zero dropout commands, bounded command speed, actual position/clearance consistency, independently recomputed summary metrics and intended-phase positive contact. Report incomplete cases without claiming native success; contact qualification is not force-limit or release acceptance. Register 20 regression cases; isolated local pytest 20 passed in 1.35 s against synthetic CSV/JSON fixtures, not native outputs; source/test Git blob hashes checked. Native execution untested: MuJoCo unavailable and direct git clone cannot resolve host. Existing completion gates and frozen baseline unchanged. From a matching repository checkout run `python -m surgiguard.native_sweep NEW_DIR --source-sha SHA` (add `--audit-only` to inspect existing outputs). Native positive-contact qualification, actual controller performance, full regression and video review remain pending.

## v0.99.39 native contact evidence qualification
Distinguish any positive native contact from positive contact during the intended contact phase; zero-force traces no longer appear as affirmative contact evidence. Add three regression cases for absent, off-phase and intended-phase contact. Tests pending execution; previous 19 helper passes and two native skips are historical evidence only. No change to completion gates or frozen baseline. Native execution and positive-contact validation remain pending.

## v0.99.38 native staged controller bridge
Implement exploratory native bridge using the existing rigid virtual needle and validated 17-coordinate (16 actuated + passive mount) contact model. Translate task coordinates around the home tip, schedule 100 Hz stereo/conditioning commands with integer physics substeps, use existing bounded IK and saturated joint PD, reset filter on phase transitions and hold joint reference during observation loss, inhibit positive Z advance on measured normal-force threshold, record per-physics-step actual tip clearance/speed/tracking/contact and separately labelled analytical filament tension. Compare raw and combined with matched scenario/seed; emit native model and CSV hashes and revision-labelled summary. Register 21 regression cases: isolated local pytest 19 passed, 2 skipped (MuJoCo absent); exact source/test blobs checked. No native execution, physical grasp, positive-contact control or native limit performance verified. The reference-level constraint and force inhibition are not physical guarantees; dynamic overshoot and insufficient contact are possible and must be measured. From repository root run `python -m surgiguard.native_staged NEW_DIR --source-sha SHA --scenario nominal` (also noisy/outage). At 2 ms physics step each full path is planned for 3500 samples, not measured. Existing gates and frozen baseline unchanged; full regression, native smoke/full runs, positive-contact evidence, coupled dynamics validation and video review pending.

## v0.99.37 staged multi-controller ablation and fault suite
Combine rectified stereo, velocity servo, tremor, conditioning, static boundary projection, predictive contact limiting and analytical filament tension in a five-phase ideal Cartesian experiment. Four controller ablations, three matched scenarios (nominal, high noise and two 400 ms outages), 700 samples per path, 8400 total; reproducible CSV with SHA-256 and revision-labelled JSON. Add 27 regression cases, including five additional seeds; register in targeted regression. Isolated local pytest for the three coupled suites: 51 passed in 2.83 s using exact prior coupled source/test blobs and copied relevant parent dependency functions, not a full repository checkout. Default seed raw total clearance/force/tension exceedances 297/448/687, combined 0/0/0 at 1e-9 tolerance. Across default scenarios combined peak force 0.10 N, peak tension 0.12 N, zero final reactions; tracking RMSE 13.107/13.193/13.251 mm versus raw 10.074/10.245/11.140 mm. Static ideal constraints and prescribed filament only; no native dynamics, physical grasp, or clinical interpretation. Run `python -m surgiguard.staged_benchmark NEW_DIR --source-sha SHA` from a matching checkout. Existing gates and frozen baseline unchanged; full regression, integrated protocol, native coupling and video review pending.

## v0.99.36 analytical contact and filament benchmark
Add matched virtual tip contact/retraction/pull phases with unilateral Kelvin-Voigt contact and prescribed filament tension, positive-speed limiting from post-step force prediction, disturbance and dropout hold, and revision-labelled CSV/JSON evidence. Register fourteen targeted regression cases. Isolated local pytest against copied indentation_force and suture_tension parent functions: 14 passed after correcting one test expectation. 450 samples per mode; peak contact 0.324530/0.100000 N, peak tension 0.899989/0.120000 N, contact exceedances 147/0 and tension exceedances 179/0 (unlimited/limited, 1e-9 N tolerance). Both release to zero contact force; final X 39.9998/24.4 mm, showing displacement trade-off. These are analytical reactions with synthetic limits, not physical tissue or native robot dynamics. The previous coupled stereo benchmark is unchanged; combining both in native dynamics remains pending. Run `python -m surgiguard.coupled_contact NEW_DIR --source-sha SHA` from matching checkout. Existing completion gates and frozen baseline unchanged; full regression, integrated protocol and video review pending.

## v0.99.35 coupled ideal-kinematic ablation benchmark
Couple noisy rectified stereo observations, proportional servoing, injected 10 Hz velocity disturbance, causal filtering/scaling and downstream static plane projection. Compare raw, conditioned and projected paths on identical observations with hold-and-reset on dropout, SI telemetry and revision-labelled JSON/CSV CLI output. Add ten regression cases to the targeted suite. Local isolated execution using the relevant copied parent dependency functions: 10 passed; default 200 samples per mode, negative clearance samples 130/76/0, minimum clearance -19.859/-15.109/0 mm, tracking RMSE 25.735/33.935/35.751 mm (raw/conditioned/projected). These are synthetic kinematic results, not a native simulation or full checkout validation. Existing gates and frozen baseline unchanged. Run `python -m surgiguard.coupled_benchmark NEW_DIR --source-sha SHA` from a matching checkout. Native coupling, full regression, integrated protocol and video review remain pending.

## v0.99.34 JUnit decimal count comparison
Compare normalized ASCII decimal counts without integer conversion limits; preserve exact count matching and leading-zero support. Two regression cases added; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.33 JUnit count lexical validation
Require ASCII decimal count declarations, rejecting signed, whitespace-padded, underscored and Unicode numerals. Five regression cases added; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.32 JUnit namespaced count declarations
Reject namespaced suite and aggregate count attributes rather than silently ignoring contradictory declarations. Eight regression cases added; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.31 JUnit namespace ambiguity
Reject namespaced structural and outcome elements rather than silently counting a namespaced failure as a passing testcase. Three regression cases added; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.30 JUnit encoding error handling
Reject unsupported XML encoding declarations as invalid JUnit evidence instead of propagating parser exceptions. Two regression cases added; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.29 JUnit suite hierarchy validation
Reject suites hidden inside testcases or arbitrary wrappers and nested aggregate roots, while retaining nested testsuite support. Four regression cases added; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.28 JUnit outcome structure validation
Reject failure, error and skipped outcome elements outside a direct testcase parent; malformed nested outcomes must not become passing evidence. Six regression cases added; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.27 JUnit testcase structure validation
Reject testcase elements outside a direct testsuite parent so malformed nested or misplaced cases cannot establish passing evidence. Three regression cases added; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.26 aggregate JUnit consistency
Validate declared aggregate testsuites counts against descendant testcase outcomes, rejecting contradictory evidence before completion. Four parameterized regression cases added; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.25 pinned Git object verification
Disable Git replacement objects during checkout verification to prevent replacement refs from substituting pinned commit or tree objects. Add regression coverage; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.24 checkout Git environment isolation
Remove inherited GIT_DIR, GIT_WORK_TREE, GIT_INDEX_FILE and GIT_COMMON_DIR from checkout verification subprocesses so caller overrides cannot redirect revision or cleanliness checks. Regression execution pending; existing gates unchanged. Integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.23 warning policy isolation
Remove inherited PYTHONWARNINGS so external warning filters cannot silently suppress diagnostics or change regression outcomes. Add regression coverage. Execution pending; existing gates unchanged. Integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.22 validation regression repair and version isolation
Correct the existing-output regression to use an existing sibling directory rather than an ancestor, which is now rejected earlier by design. Remove inherited PYTEST_VERSION_OVERRIDE and add regression coverage. Execution pending; existing gates unchanged. Integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.21 reject ancestor evidence directories
Reject output directories that contain the source checkout explicitly, before any evidence setup. One regression added; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.20 explicit regression temporary directory
Place pytest temporary artifacts in the fresh external evidence directory via --basetemp, avoiding inherited system temporary directory placement and retaining test artifacts for diagnosis. One regression added; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.19 pytest debug isolation
Remove inherited PYTEST_DEBUG to prevent pytest debug tracing from creating checkout artifacts during targeted validation. One regression added; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.18 unbuffered validation diagnostics
Enable unbuffered Python subprocess output to reduce loss of diagnostics on timeout. One regression added; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.17 nonzero exit diagnostics
Record nonzero subprocess return codes in validation logs while preserving output and failure gates. One regression added; execution pending. Integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.16 timeout diagnostics
Record the configured timeout in the validation subprocess log, preserving partial output and the existing timeout failure status. One regression added; execution pending. Integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.15 subprocess launch diagnostics
Record operating-system launch errors in the corresponding validation log while preserving the execution_error status and completion gates. One regression added; execution pending. Integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.14 preserve validation assertions
Remove inherited PYTHONOPTIMIZE from validation subprocesses to prevent optimized mode from stripping ordinary Python assertions. One regression added; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.13 interpreter home isolation
Remove inherited PYTHONHOME from validation subprocesses to avoid redirecting interpreter library resolution away from the selected Python executable. One regression added; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.12 user-site isolation
Disable Python user-site package loading in validation subprocesses to reduce environment-dependent imports. One regression added; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.11 pytest entry-point isolation
Disable automatic third-party pytest plugin loading in the local validation environment. One regression added; execution pending. Existing gates unchanged; integrated validation, full regression, coupled dynamics and video review remain pending. No new native measurements or clinical claims.

## v0.99.10 explicit pytest plugin environment isolation
Remove inherited PYTEST_PLUGINS from validation subprocess environments to prevent caller-injected plugins from altering targeted regression collection or outcomes. One regression added; execution pending. Existing gates unchanged; integrated validation, full regression and video review remain pending. No new native measurements or clinical claims.

## v0.99.9 isolated pytest configuration
Override pytest configuration addopts explicitly so repository or external configuration cannot silently deselect targeted regression cases. One regression added; execution pending. Existing gates unchanged; integrated validation, full regression and video review remain pending. No new native measurements or clinical claims.

## v0.99.8 targeted regression environment isolation
Remove inherited PYTEST_ADDOPTS from validation subprocess environments so caller options cannot silently deselect targeted regression cases. One regression added; execution pending. Existing gates unchanged; integrated validation, full regression and video review remain pending. No new native measurements or clinical claims.

## v0.99.7 explicit submodule cleanliness
Force Git status to inspect submodule changes regardless of repository ignore configuration during both checkout checks. One regression added; execution pending. Existing gates unchanged; integrated validation, full regression and video review remain pending. No new native measurements or clinical claims.

## v0.99.6 final evidence inspection ordering
Inspect native artifact integrity and regression JUnit only after all experiment subprocesses and the final checkout verification, avoiding stale pre-experiment evidence snapshots. One regression added; execution pending. Existing gates unchanged; integrated validation, full regression and video review remain pending. No new native measurements or clinical claims.

## v0.99.5 post-execution checkout verification
Recheck the clean source checkout and exact revision after all subprocesses before collecting final experimental evidence or writing a completion report. Reject changed checkouts without relaxing existing gates. One regression added; execution pending. No new native measurements or clinical claims. Integrated validation, full regression and video review remain pending.

## v0.99.4 benchmark metric status counts
Expose per-experiment counts of available, missing, invalid and unavailable metrics for validation triage without changing completeness gates. One regression case added; execution pending. No new native measurements or clinical claims; integrated validation and media backlog remain open.

## v0.99.3 benchmark provenance diagnostics
Expose the valid declared source SHA for each benchmark row, including stale evidence, without exposing metrics from other revisions. Invalid or missing revisions remain null. Four regression cases added; execution pending. No new native measurements or clinical claims; integrated validation and media backlog remain open.

## v0.99.2 malformed benchmark structure diagnostics
Distinguish malformed nested metric containers from absent keys, without weakening completeness gates or discarding valid sibling metrics. Three regression cases added; execution pending. No new native measurements or clinical claims. Integrated validation, full regression and media review remain pending.

## v0.99.1 explicit protocol completeness gate
Require all seven execution, provenance, integrity and benchmark-metric completeness checks before reporting targeted protocol completion; expose named blockers and retain full-regression, coupled-dynamics and media backlog. Twelve isolated gate tests passed locally; tested source and test Git blobs verified. Updated protocol integration cases remain unexecuted; MuJoCo unavailable in local test environment. No new native measurements or clinical claims. Do not label v1.0 ready until integrated validation is executed. Next: run the integrated protocol in a verified native environment, resolve failures and audit evidence.

## v0.99.0 stricter regression evidence gate
Inspect JUnit testcase outcomes and declared suite counters; empty, skipped, malformed, failed, inconsistent or missing reports cannot establish targeted protocol completion. Include regression evidence counts in the JSON report. Ten isolated helper tests passed locally; two additional protocol cases and full integration execution remain pending. No new native measurements or clinical claims. Existing gates, frozen baseline, media backlog and storage mitigation unchanged. Next: execute integrated validation and resolve outstanding failures before a v1.0 release.

## v0.98.0 descriptive quantitative benchmark assessment
Add fixed-schema, unit-labelled metrics for all five independent synthetic experiments in the collected evidence report. Preserve legitimate zeros and signed quantities, reject nonfinite or domain-invalid values, and withhold metrics for missing or mismatched revisions. Report metric completeness independently of existing protocol execution completeness; neither establishes performance acceptance or clinical validation. Nine regression cases added; execution pending. Existing gates, frozen models, storage mitigation and native/video validation backlog unchanged. Next: execute targeted regression and resolve integration defects before release.

## v0.97.0 independent experimental evidence integration
Extend the local validation protocol with five separately logged experiments: native matched needle grasp, analytical suture, motion conditioning, orthopedic boundary and ideal stereo servo. Collect fixed-path summary/CSV evidence, source SHA and digests; require all five successful subprocesses and current-revision outputs for targeted protocol completion. The experiments remain independent, not coupled dynamics or clinical validation. Six new regression cases and updated protocol cases; execution pending. Full regression, coupled integration and video review remain pending. Next: benchmark result assessment and report completeness.

## v0.96.0 revision-scoped local validation protocol
Add `python -m surgiguard.validation_protocol --source-sha SHA --output NEW_DIR` for a clean matching Git checkout and a fresh output directory outside it. Run targeted regression and independent headless nominal native twin, record subprocess outcomes, logs, JUnit and native integrity report; timeout/failure/missing evidence cannot yield protocol completion. No CI dispatch, media upload, clinical validation or integrated experimental dynamics. Ten regression cases added; execution pending. Full regression, native experimental integration and video review remain pending. Next: connect synthetic experiment evidence generation to the local protocol.

## v0.95.0 consolidated native evidence inspection
Add optional `--native-directory` to the consolidated report. Verify the fixed native manifest schema, caller-asserted revision and actual summary/CSV/URDF bytes; distinguish missing, invalid, tampered, current and other-revision evidence. Reject unexpected manifest filenames; no manifest-selected filesystem paths or inferred validation. Eight regression cases added; execution pending. No native measurements, clinical claims or video verification. Existing gates and storage mitigation unchanged. Next: connect native and experimental execution into a revision-scoped validation protocol.

## v0.94.0 native modular twin evidence manifest
Add opt-in `python -m surgiguard.modular_twin --source-sha SHA` to label the native summary and produce a deterministic manifest with exact byte counts and SHA-256 digests for summary JSON, motion CSV and URDF. Reject missing/empty artifacts and mismatched revision, and remove stale manifests before execution. Caller-asserted revision, not authentication or validation; video is not covered by this manifest. Five regression cases added; execution pending. No new native measurements or clinical claims. Preserve existing gates and storage mitigation. Next: link native manifests into the consolidated evidence report.

## v0.93.0 summary artifact integrity
Add optional `--artifact-manifest` JSON mapping registered experiment names to caller-asserted `source_sha` and `summary_sha256`; compare exact bytes of explicitly supplied summary files, report missing/invalid/mismatched/current/other-revision states. No manifest-selected paths, authentication, native validation, or clinical claim. Eight targeted tests passed locally, including the CLI regression, with tested Git blob identities verified; full suite and native validation pending. Preserve all validation backlog and storage mitigation. Next: native evidence generation and report linkage.

## v0.92.0 revision-linked validation backlog
Extend consolidated JSON report with per-experiment pending regression, native integration and artifact review checks, retaining evidence status and source SHA even for other-revision summaries. Current provenance never clears validation requirements. Two regression cases added; execution pending. No new native measurements or clinical claims. Existing gates and video backlog unchanged. Next: explicit artifact manifest linkage with revision and integrity checks.

## v0.91.0 consolidated evidence report CLI
Add read-only `python -m surgiguard.evidence_inventory --source-sha SHA` with optional explicit JSON paths `--grasp`, `--suture`, `--motion-conditioning`, `--boundary`, `--stereo-servo`. Deterministic JSON reports provenance and explicitly marks validation not assessed; unreadable or malformed files fail visibly. Four regression cases added; execution pending. No native integration, clinical claim or new measurements. Preserve all gates and validation/video backlog. Next: consolidated native validation backlog and artifact linkage.

## v0.90.0 revision-aware evidence inventory
Add a read-only inventory of registered synthetic experiment summaries, distinguishing missing, invalid, other-revision and current-revision evidence. A matching caller-asserted SHA is not authentication or a test pass. No native integration or clinical claim. Regression execution pending; retain native validation and video backlog. Next: connect inventory to consolidated report CLI.

## v0.89.0 deterministic stereo servo evidence
Add CSV telemetry and JSON summary from one matched synthetic servo run, with explicit SI post-step time, missing estimate fields, dropout flags, complete protocol and caller-asserted full source SHA. Five regression cases added; execution pending. No native dynamics or clinical claims. Preserve existing gates and validation/video backlog. Next: digital twin integration planning and report evidence inventory.

## v0.86.0 synthetic stereo tracking benchmark
Add seeded matched 3D point tracking with right horizontal pixel noise, explicit rejection counts, position/depth RMSE and first-order predicted depth RMS sigma conditional on accepted samples. Seven regression cases added; execution pending. No image matching, native coupling or clinical claims. Prior Windows runner evidence at d46fca97: 191 tests passed, one SciPy DLL application-control failure; native modular twin rendered successfully (2000 steps, 128 parity configurations, zero nominal contact samples). Preserve all gates and remaining validation backlog. Next: bounded Cartesian visual servoing.

## v0.85.0 stereo depth uncertainty
Add first-order disparity-to-depth standard deviation with fixed calibration, explicit pixel/SI units and finite input/output checks. Six regression cases added; execution pending. Small-noise approximation only, not a confidence bound, native measurement or clinical claim. Existing gates and validation/video backlog retained. Next: synthetic tracking benchmark.

# v0.80.0 — Sampled planar velocity projection

Add single-plane sampled normal-velocity projection in SI units, preserving tangential and inward motion and preventing further outward motion when penetrating. Nine regression cases added; execution pending. Static plane and constant step velocity only; no native coupling or clinical claim. Existing gates and validation/video backlog retained. Next: multiple-plane constraints and infeasibility handling.

## v0.75.0 causal motion conditioning
Add independent three-axis Cartesian velocity low-pass conditioning with exact exponential coefficient, explicit unscaled state, SI timestep and cutoff, and uniform scaling in [0,1]. Eight regression cases added; execution pending. No measured attenuation, native coupling or clinical claim. Existing safety gates must remain downstream and are unchanged. Preserve native validation/video backlog until Actions quota reset. Next: matched synthetic frequency-response and lag benchmark.

## v0.70.0 synthetic puncture state
Add a caller-carried irreversible single-site puncture flag, advancing-contact force threshold and lower constant advancing resistance after puncture. Withdrawal and separation produce zero post-puncture force; no healing, fracture energy, native coupling or biological calibration. Nine regression cases added; execution pending. Existing indentation, grasp and force gates unchanged. Native validation and video backlog retained. Next add sampled puncture trajectory and event telemetry.

## v0.68.0 synthetic indentation surrogate
Add an independent unilateral Kelvin-Voigt indentation law with SI stiffness, damping, signed depth and velocity, nonadhesive reaction clipping and finite-input checks. Ten analytical regression cases added; execution pending. No native coupling, puncture, biological calibration or clinical claim. Preserve prior grasp and force-control gates. Next add a controlled indentation trajectory and force/work telemetry, then a separately scoped puncture state model. Native validation and video backlog remains pending until Actions quota resets.

## v0.67.0 optional native grasp video
Add opt-in paired native MuJoCo rendering via a post-step callback, sampled every 20 physics steps at 25 fps, open trial left and closed trial right. Existing CSV/JSON protocol and gates retained. Requires imageio/FFmpeg and working GL. Callback regression added; tests and MP4 execution pending. No new measurements or clinical claims. Next synthetic tissue interaction.

## v0.65.0 phase-labelled grasp evidence export
Add deterministic CSV and JSON serialization of validated matched unloading traces, explicit SI columns, sample-index phase labels (including zero load), recomputed metrics and caller-supplied full source SHA. Seven regression cases added; execution pending. No new native measurements or clinical claims. Next integrate native experiment runner and artifact generation.

## v0.64.0 matched actuated unloading
Compare independent open and closed trials through force removal with identical timing, signed load and friction. Check matched trace length and timebase; report existing loaded and residual slip metrics separately. Six regression cases added; execution pending. No new native measurements or clinical claims. Next export phase-labelled telemetry and provenance.

## v0.63.0 controlled external-load removal
Add optional zero-force unloading with jaw commands held fixed and separate residual signed slip, peak unload displacement and bilateral contact fraction. Preserve default trace behavior and loaded metrics. Six regression cases added; execution pending. No native performance or clinical claim.

## v0.62.0 matched actuated loaded-phase metrics
Compare independent open and closed trials with identical load and timing. Report peak absolute and final signed slip relative to last closure sample, bilateral contact fraction and mean absolute normal-force asymmetry. Reject invalid timebase, load protocol and negative normals. Six regression cases added; execution pending. Final slip is measured under load, not residual after release. No native performance or clinical claim. Next add unload phase and retention evidence export.

## v0.61.0 actuated closure and load telemetry
Add fresh-state open/closed actuated trials with named joint travel, bilateral solver normal forces, signed needle displacement, time and applied load in SI units. Explicit closure/load phases and signed free-body negative controls; no retention acceptance threshold. Six regression cases added; native execution pending. Next summarize matched loaded-phase retention and slip metrics.

## v0.60.0 actuated synthetic pinch fixture
Add independent opposing slide-joint jaws with bounded position commands and actuator force, retaining the free needle and fixed-gap controls. SI units; synthetic parameters only. XML structure, invalid inputs and native closure regressions added; execution pending. No measured grasp or clinical claim. Next record closure telemetry and matched loaded retention.

## v0.59.0 matched retention sweep
Add a deterministic friction/load matrix of independent matched overlap and clearance trials, with signed loads in N, dimensionless friction and explicit step counts. Reject empty, duplicate and invalid conditions. Protocol regressions added; native execution pending. No physical retention performance or clinical claim.

## v0.58.0 matched retention controls
Add matched fixed-jaw overlap and clearance trials with identical signed load, friction, timestep and settling protocol. Report peak absolute displacement and bilateral contact fraction for each trial; no pass threshold or native performance claim. Native regression execution pending.

## v0.57.0 tangential needle response trace
Add fresh-state constant world-Y loading after a configurable settling interval, with elapsed time, signed needle displacement and independent jaw normal forces in SI units. Native clearance controls compare signed displacement against semi-implicit free-body integration; invalid input regressions added. Native execution pending; no retention or slip performance claim. Next compare closed-jaw retention and clearance under matched loads.

## v0.56.0 isolated free-needle contact fixture
Add an independent native MJCF capsule with six free degrees of freedom and two fixed opposing jaw surfaces, named per-jaw solver normal-force telemetry, and positive overlap/negative clearance controls. This is an initial contact fixture, not dynamic retention, actuated grasp, tissue or clinical evidence. Native tests pending; next add tangential load and retention measurement. Preserve all earlier experiments.

## v0.55.0 synthetic planar pinch screen
Add a separate quasi-static two-contact Coulomb feasibility screen with equal prescribed normal forces, explicit SI units, signed tangential load and moment, and per-contact friction margin. Eight isolated local pytest cases passed (balanced load, signed moments, zero friction, invalid inputs). This is not native physical grasp, force closure, dynamic slip or clinical evidence. Existing virtual grasp and force-control experiments remain unchanged. Native CI deferred until quota reset; next build a free-needle contact fixture with positive and negative controls.

## v0.54.1 unpaired evidence provenance
Preserve the recorded source revision for unpaired benchmark rows in JSON and CSV without promoting them to paired evidence or filling missing metrics. Add regression for mismatched control revision and absent evidence. No new native measurements; execution pending.

## v0.54.0 benchmark CSV export
Read-only CSV export preserving missing metrics and genuine zeros.

## v0.52.0 registered benchmark inventory
Add read-only `python -m surgiguard.force_sweep_queue --benchmark` JSON inventory of seven registered cases, explicitly distinguishing missing, unpaired and paired evidence. Validate case/load identity, same-revision control provenance and finite nonnegative paired RMSE. Preserve source SHA per row; cross-revision aggregation is descriptive, not a controlled comparison. Regression added; execution pending due to Actions quota. No new native measurements.

## v0.51.0
Persist per-case haptic telemetry and a matched zero-load comparison using a fresh control simulation under the same source revision for each nonzero trial. Preserve the registered ledger and existing gates; no cross-revision trace pairing. Native execution remains unvalidated while Actions quota is exhausted.

## v0.48.0 simulated scalar haptic cue

## v0.50.0
Add matched zero-load versus signed-load trace comparison with strict 500 Hz protocol checks, pre-pulse equality and pulse/post-pulse paired force RMSE and haptic cue RMSE. Synthetic analysis only; native execution pending until Actions quota resets January 1, 2027.
Add independent opposing normal-force cue with 0.12 N amplitude and 0.6 N/s slew limits, explicit units and invalid-state rejection. These are synthetic parameters, not hardware ratings. No coupling to robot control, passivity or clinical claim. Existing matched sweep remains unchanged; latest queue run 47859748370 failed before runner assignment, with no artifacts. Native integration and matched comparison remain pending.

# Changelog

## 0.47.0
- Register finite matched load sweep with native scheduled experiment runner, artifact upload, and append-only research evidence commits; retain prior force experiment and record measured limitations.

## 0.46.0
- Add external passive-slide load pulse benchmark with sustained tracking-band and contact recovery metrics; record validated commanded reacquisition evidence. Native verification pending.

## 0.45.0
- Add opt-in bounded contact seek and commanded release/reacquire benchmark; preserve v0.44.0 force trace and record its measured shortfall. Native validation pending.

## 0.44.0
- Add exploratory bounded scalar force feedback and native telemetry; record verified physics-rate baseline.

## 0.43.0
- Add physics-rate compliant contact audit and record verified v0.42.1 baseline.

## 0.42.1
- Validate passive mount layout separately from strict 16-axis robot loader; retain original failed CI evidence.

## 0.42.0
- Add passive spring-mounted contact surrogate with displacement telemetry and native regression tests.

## 0.41.0
- Add selective native needle contact surrogate and positive/negative force controls; record Cartesian baseline results.

## 0.40.0
- Add independent Cartesian needle reference and bounded damped least-squares IK; retain joint-space baseline.

## 0.39.0
- Record successful native MoveIt execution; add synthetic rigidly attached curved needle tracking baseline and native CI.

## 0.38.2
- Require active joint-state broadcaster and advancing complete state samples before MoveIt execution; preserve failed-run telemetry.

## 0.38.1
- Gate MoveIt execution on active native controller and action discovery; preserve v0.38.0 failure evidence. Runtime pending.

## 0.38.0
- Record verified v0.37.2 evidence; add native MoveIt execution manager integration and runtime gate. Pending CI.

## 0.37.2
- Supply explicit synthetic acceleration limits for all 16 MoveIt axes and declare PyYAML test dependency. Runtime pending.

## 0.37.1
- Repair malformed MoveIt CI YAML and add structural regression; runtime pending.

## 0.37.0
- Repair MoveIt launch interpreter mismatch diagnosed from original CI artifact; preflight imports and surface launch/service diagnostics. Runtime pending. v0.36.1 native model gates passed.

## 0.36.1
- Preserve verified v0.36 native measurements and enforce full-population model fidelity gates with negative controls. Scoped synthetic model acceptance achieved at v0.36.0; new gate CI pending.

## 0.36.0
- Add original offline instrument variants, named TCPs, model generation, native workspace, Jacobian, RCM and mass/inertia consistency audits, four regression cases and native 12-second demonstration. Verification pending.

## 0.35.0
- Add native MoveIt planning package and matching SRDF collision semantics, ROS state validity negative control, OMPL planning and explicit position-only execution with independent native path samples. Runtime pending; controller manager integration remains separately tested.

## 0.34.0
- Add separate native ros2_control package with SystemInterface plugin, controller manager, standard trajectory controller, broadcaster, live measured-state validation and recorded replay. Build/runtime pending. Record v0.33 verified action evidence.

## 0.33.0
- Implement limited position-only FollowJointTrajectory action, simulation-time interpolation, validation, feedback and cancellation, seven contract regression cases and native ROS action smoke/video. Runtime CI pending. Record v0.32 actual graph evidence.

## 0.32.0
- Add ROS 2 Jazzy installable simulation package, generated URDF, named joint commands, simulation clock, TF graph integration test and recorded telemetry video; runtime CI pending. Record verified v0.31 native parity and motion results.

## 0.31.0
- Start modular twin phase: separate 16-axis model, axial roll, collar/jaw-pad geometry, native URDF export, independent FK parity and motion benchmark, tests and video pending. Preserve v0.30 evidence.

## 0.30.0
- Close scoped collision avoidance research benchmark: 780 registered paired trials, 24/24 prospective contact-free goals with >=10 mm clearance and independent witnesses, 56/56 retrospective alternate witnesses. Preserve failed historical audits and adverse results; no clinical or unrestricted approval. Add final evidence gate, five regression cases and full regression workflow.

## 0.30.0rc7
- Preserve 56 completed goal pairs and failed original witness results, add independent geometric retract-wait-detour witness and retrospective audit, preregister 24 fresh pairs for prospective confirmation; controller unchanged.

## 0.30.0rc6
- Add measurement-driven departure interlock for a single temporary obstruction, preserve rc5 defaults and register 24 disjoint paired goal tests. Four regression cases and native video pending.
- Record rc4 evidence: 4/4 goals, zero physical contacts, all four clearance targets missed.

## 0.30.0rc5
- Parameterize dynamic goal experiments without changing defaults; register 32 fresh paired scenarios, independently audited geometric witnesses, complete timing/population checks, goal acceptance and failure dataset, four regression cases and native video. Execution pending.

## 0.30.0rc4
- Add native dynamic goal-recovery timing governor with full/half-speed progression, bounded insertion recovery, stale-data gating and explicit unresolved outcomes. Four regression cases and four paired fixtures, native video pending.
- Record rc3 static detour evidence: 2/2 goals reached, 0/8700 contact samples and 21.82 mm executed clearance versus 5492 direct-route contact samples.

## 0.30.0rc3
- Preserve third frozen cohort (100 additional pairs), update evidence gate to 700 pairs and document adverse risk-ranked fallback failures.
- Add goal-preserving reduced-axis lattice A* detours, full-link swept edge checks, native execution comparisons, five regression cases and native MP4. Static known-obstacle scope; validation pending.

## 0.30.0rc2
- Record measured risk-ranked fallback development evidence and register independent 100-pair validation; count all fallback actions in acceptance metrics, not just retreat. Two new evidence tests and native evaluation pending. Unrestricted release remains blocked.

## 0.30.0rc1
- Consolidate 600 verified paired trials, frozen source evidence, nominal acceptance gate, explicit adverse blockers, reproducibility and release report. Four evidence-gate tests and dedicated CI; no unrestricted release.

## 0.29.3
- Add earlier missing-data trigger, bounded native fallback action ranking with cooperative deadline and explicit unresolved status; five tests and development comparison video pending.
- Record v0.29.1 local hold degradation in all three dropout fixtures.

## 0.29.2
- Register 100 new paired hold-versus-retreat trials, fixed disjoint seeds, strict timing identity/completeness checks, fallback metrics, paired exact test, report, graphs, failure CSV and native video. Four new tests; results pending.

## 0.29.1
- Add stale-sensor latched local position hold, early threshold ablation, diagnostic forecast, matched development fixtures, four tests and native video. Preserve registered v0.29 workflow and defaults. Native validation pending.
- Record v0.28 dropout failure: 244 obstacle-contact samples with unconditional retreat versus zero fixed-age baseline.

## 0.29.0
- Register 500 paired seeded native trials across nominal and adverse cohorts, scenario parameterization, independent reference audit, Wilson intervals, complete-set aggregation, five tests and representative native video workflow. Execution pending.

## 0.28.0
- Add two-obstacle native model, timestamp-aware delayed/dropout observations, unannounced motion and initial-overlap fixtures, explicit stale fallback ablation, five tests and native video job. Validation pending.

## 0.27.0
- Add budgeted warm-first continuous progress search, selective insertion retraction and incumbent refinement; matched reserve-MPC baseline, five regressions and native video. Validation pending.
- Record v0.26 native evidence: 5 tests passed, 0/4000 reserve contact samples, zero deadline misses but insufficient clearance and tracking in some fixtures.

## 0.26.0
- Combine continuous reference MPC, delayed/noisy non-oracle observations, plant mismatch, uncertainty reserve and cooperative deadline interruption. Two matched fixtures, five tests, tracking and p99 telemetry and native MP4; validation pending.

## 0.25.0
- Add two-stage continuous nonlinear reference MPC with SLSQP, sampled clearance constraints, bounded complete evaluations, explicit infeasibility reporting and matched deadline baseline. Five regression tests and dedicated native video job; execution pending.
- Verify v0.24 native deadline results: 4 passed, no deadline misses in 400 decisions but all 400 retreated.

## 0.24.0
- Add soft deadline, integration step budget, completed-forecast-only candidate selection, explicit retreat fallback and paired timing/clearance tests and render. Native results pending.
- Verify v0.23 optimization: 4 tests passed, p95 196.84 to 41.61 ms offset and 196.45 to 37.16 ms crossing, identical reference/state traces.

## 0.23.0
- Cache and vectorize full-link geometry, add incumbent-based exact pruning, paired runtime/work/equivalence telemetry and native video, four tests; native results pending.
- Verify v0.22 native results: 3 tests passed, offset obstacle contact samples 333 vs 0, with insertion and deadline tradeoffs.

## 0.22.0
- Add selective insertion retraction and asymmetric yaw constrained candidates, matched against prior obstacle-aware governor, with regression tests and native video. Execution pending.
- Record v0.20 dynamic obstacle evidence, including offset contacts and deadline misses.

## 0.21.0
- Add 40 ms delayed/noisy observations, non-oracle constant-velocity obstacle prediction, model mismatch and heuristic reserve comparison with four tests and native MP4. Verification pending.
- Record v0.19 verified performance, including missed 20 ms deadlines.

## 0.20.0
- Add native moving sphere obstacle, obstacle-aware predictive governor, matched two-fixture contact/tracking benchmark, versioned engine MP4 and five regressions. Native CI pending.

## 0.19.0
- Add 25 asymmetric yaw candidates plus retreat, linear joint-interpolation clearance certificate, reserve margin, matched synthetic external force pulses and decision-time profiling. Five new tests and independent native video job; execution pending.
- Verify v0.18 dedicated predictive CI, 4 tests passed; 912/4000 baseline versus 0/4000 predictive contact samples in two synthetic fixtures.

## 0.18.0
- Add receding-horizon six-candidate reference governor with native dynamics rollouts, explicit infeasibility flags, paired tracking/contact/clearance telemetry, two fixtures and native MP4. Four new tests and independent physics CI job; execution pending.

## 0.17.1
- Correct ambiguous native distance aggregate using rotated primitive AABB separation lower bound and overlap proxy; record every sample, add analytic regressions, version MP4. Native CI 47597430043 had 46 passed and 1 failed; rerun pending.

## 0.17.0
- Add dual seven-DOF articulated assemblies with named motors, all-cross-arm primitive collision masks, paired native contact telemetry and side-by-side engine MP4. Native verification pending CI.

## 0.16.0
- Verified native CI 47596953145: 43 tests passed; 2,000 motion samples and 4-second engine MP4.
- Add original seven-DOF articulated wrist/jaws model, coupled native motion benchmark, regression tests and native camera MP4 pipeline. Native verification pending CI.

## 0.15.0
- Correct missing native actuator application in a new paired active/passive experiment; preserve and relabel historical passive baseline.
- Configure 168 trials, including coupled excitation, strict sampling, sustained settling and applied-force telemetry; five local tests passed, one native test skipped.
- Add versioned comparison plot and MP4 generation to CI; native measurements and video pending.

## 0.14.0
- Add independent all-axis displacement and sustained terminal settling audit of native braking traces, with regression fixtures and cross-axis plot. Execution pending CI.

## 0.13.0
- Add native braking characterization across 72 initial-state and delay fixtures; preserve previous baselines. Execution pending CI.

## 0.12.0
- Verify v0.11 native feedback results from CI logs.
- Add conditional stopping envelope, braking ablation and intervention telemetry; new execution pending.

## 0.11.0
- Verify v0.10 native dual physics CI and artifact publication.
- Add feedback reference governor and paired native ablation; execution pending CI.

## 0.10.0
- Verify v0.9 native contact CI and artifact availability.
- Add dual articulated native model, inter-arm shaft/tip contact and staggered-reference ablation; new execution pending CI.

## 0.9.0
- Verify previous native MuJoCo and full regression CI success (run 46931292401).
- Add isolated tip-sphere contact scenario, axial reference guard, native force telemetry and paired benchmark/video generation.
- Eight local tests passed, one native test skipped; new contact physics metrics pending CI.

## 0.8.0
- Add articulated gimbal/slider geometry, torque-driven lumped dynamics and model-compensation ablation.
- Execute 4,000 integration steps and seven targeted tests; generate articulated render, video and measured summary.
- Add original MJCF model and separate native MuJoCo CI gate; native engine execution pending.

## 0.7.0
- Add fixed-pivot dual-RCM shaft motion supervisor with nonlinear joint interpolation clearance bound.
- Execute 48 paired synthetic trials, 7680 telemetry rows and 8 targeted tests in reconstructed local environment.
- Generate comparison video and plot; document substantial crossing tracking tradeoff.

## 0.6.0
- Add independent 3D capsule clearance and interval audit with supplied uncertainty bound.
- Execute 128 analytic synthetic fixture trials and 13 targeted tests; generate CSV, JSON, plot and MP4.
- Preserve prior controllers and benchmarks; integrate new evidence generation into CI.

## 0.5.0
- Independent continuous interval tip clearance audit with conservative curvature bound; execution pending.

## 0.4.1
- Execute paired planar planning validation in a locally reconstructed Python environment; publish measured aggregate evidence and limitations.

## 0.4.0
- Experimental visibility-graph planning ablation; runtime verification pending.

## 0.3.0
- Analytic reference velocity feedforward and exact separable box-constrained RCM differential IK.
- Independent numerical reproduction; Python regression and media pipeline pending CI.

## 0.2.0
- Ideal 3D trocar kinematics and trajectory benchmark.

## 0.1.0
- Planar safety simulation and baseline comparisons.


## v0.49.0 native force trace haptic replay
Export physics-rate simulated haptic cue alongside measured contact magnitude in the disturbance experiment, with peak amplitude and slew metrics and native regression. Offline replay is independent of robot control; no passivity or hardware claim. Prior v0.48 general CI 47885720409 failed before runner assignment, zero artifacts; new native evidence pending. Matched signed-load comparison remains next.

## v0.53.0
Add read-only SVG visualization of registered paired force/haptic RMSE in mN, preserving missing/unpaired status and genuine zero values. Cross-revision display is descriptive only. Regression added; native validation pending due to Actions quota.


## v0.66.0 native grasp evidence runner
Add a native matched-unloading CLI producing validated CSV and JSON in a new output directory; explicit source SHA and protocol parameters. Regression execution pending; no new native measurements. Video rendering remains pending.


## v0.69.0 prescribed indentation cycle
Add triangular loading/unloading with midpoint SI telemetry (phase, time, depth, velocity, compressive force, cumulative signed work in J). Separate interval velocities avoid reversal ambiguity. Seven regression cases cover elastic work cancellation, damped work and invalid protocols; execution pending. Synthetic analytical model only, no puncture or native coupling. Preserve existing gates and validation/video backlog. Next: synthetic puncture state transition.

## v0.71.0

Add sampled triangular puncture trajectory with persistent state, zero-based first-event index (or None), SI force/work telemetry and five regression cases. Midpoint detection is resolution-dependent; no fracture-energy, native coupling or clinical claim. Tests and native video pending; retain validation backlog. Next: synthetic suture tension model.


## v0.72.0 synthetic suture tension
Add independent unilateral Kelvin-Voigt filament tension with explicit SI rest length, stiffness, damping and signed length rate. Slack carries zero force; shortening cannot produce compression. Twelve regression cases added; execution pending. No knot, rupture, biological calibration or native coupling. Preserve all prior gates and validation/video backlog. Next: prescribed tensile loading cycle and work telemetry.


## v0.73.0 prescribed suture loading cycle
Add triangular length trajectories with midpoint SI tension and signed work telemetry, slack controls and nine regression cases. Execution pending; no native coupling, knot, rupture or clinical claim. Preserve prior gates and validation/video backlog. Next: synthetic suture evidence export.


## v0.74.0 synthetic suture evidence export
Add deterministic SI CSV and JSON summary with caller-supplied full source SHA, complete protocol, sample count, peak tension and net signed work. Six regression cases added; execution pending. Provenance is caller asserted, not independently authenticated. Analytical simulation only; no native measurements, clinical claims or new video. Preserve prior gates and validation backlog. Next: tremor filtering and motion scaling.


## v0.76.0 matched sinusoidal motion benchmark
Add offline steady-state sinusoidal gain and phase-delay estimation using matched input/output samples over integer cycles after a configurable settling interval. Report unscaled filter and scaled output gains separately; reject aliasing and invalid protocols. Four regression cases added; execution pending. No native measurements or clinical claims; retain existing gates and validation/video backlog. Next: mixed voluntary-motion/tremor benchmark.

## v0.77.0 mixed voluntary-motion and tremor benchmark
Add coherent same-axis two-tone projection with separate unscaled gains and matched scaled tracking RMSE against intended velocity. Six regression cases added; execution pending. Synthetic only; no native measurements, clinical claim or safety gate changes. Retain validation/video backlog. Next: motion-conditioning evidence export and integration planning.

## v0.78.0
Add deterministic synthetic two-tone CSV/JSON evidence from the same benchmark run, with SI telemetry, caller-asserted full source SHA and complete protocol. Five regression cases added; execution pending. No native coupling or clinical claims. Preserve downstream safety gates and native validation/video backlog. Next: synthetic orthopedic boundaries.


## v0.79.0 synthetic orthopedic plane clearance
Add independent signed sphere-to-plane clearance in SI units, normalized inward normal and finite geometry validation. Nine regression cases added; execution pending. Infinite static plane and spherical tool proxy only; no native coupling, clinical claim or safety gate changes. Preserve validation/video backlog. Next: bounded normal velocity projection for sampled tool motion.


### v0.81.0 — simultaneous orthopedic plane constraints
Dykstra projection preserves the nearest feasible Cartesian command within numerical tolerance for static planes. The non-worsening penetration policy always admits zero velocity; iteration exhaustion raises rather than returning an unchecked command. Five new regression cases pending execution; native integration, CI and video validation remain in the backlog. Synthetic simulation only.


## v0.82.0
Add matched constant-command synthetic corner trajectory benchmark with independent projected/unconstrained paths, signed minimum clearance including initial state, and velocity distortion RMSE. Six regression cases added; execution pending. Static spherical proxy only; no native coupling or clinical claim. Retain all prior gates and native validation/video backlog. Next: boundary evidence export.


## v0.83.0 boundary evidence export
Add deterministic SI CSV and JSON from the same matched corner trajectory, with complete protocol, caller-asserted full source SHA and finite telemetry checks. Five regression cases added; execution pending. Initial-state clearance remains included in summary metrics. Synthetic static geometry only; no native coupling or clinical claims. Preserve existing gates and native validation/video backlog. Next: synthetic stereo projection and visual servoing.


## v0.84.0 rectified synthetic stereo geometry
Add independent ideal rectified pinhole projection and disparity reconstruction, explicit pixel intrinsics and SI baseline/depth, positive-depth and finite-input checks. Nine parameterized regression cases added; execution pending. No image matching, calibration, native coupling or clinical claims. Preserve prior gates and native validation/video backlog. Next: disparity uncertainty and tracking benchmark.

## v0.87.0 — bounded Cartesian servo
Add same-frame Cartesian proportional velocity command with Euclidean speed cap, sampled no-overshoot bound and zero command for missing target. Nine regression cases added; execution pending. Ideal kinematics only, no native coupling or clinical claim; downstream gates unchanged. Next: matched sampled stereo servo trajectory and dropout metrics.


## v0.88.0 matched stereo servo trajectory
Add matched ideal truth-guided and stereo-guided sampled paths with shared initial state, seeded disparity noise, explicit forced dropout indices, missing-sample counts, post-step tracking RMSE and final error. Six regression cases added; execution pending. No native dynamics, clinical claims or safety gate changes. Retain prior validation and video backlog. Next: deterministic servo evidence export.
