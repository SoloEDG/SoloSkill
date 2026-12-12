# Final focused review

2026-12-12. No baseline/submission source or fixture was repaired, no solution was merged, and no remaining prompt was implemented. `BLIND_REVIEW.md` is unchanged (SHA-256 `d21a6efefb94c575f9c61138b39cf057bc66a036717e38fe7e250740d79d913f`). Protected input hashes were checked after execution. Raw outputs, build diagnostics, command/exit records, traces and generated acceptance artifacts are in [final-review-logs](final-review-logs/).

**Disposition:** the requested document is complete: **6 Feature iterations, 5 optimizations, 1 bug fix**. It is **not a qualified collection**. Neither pilot meets the all-H-difficult requirement or the 50-call requirement. R01's supplied acceptance/benchmark passes this rerun; R02's numerical audit passes, but its benchmark fails one timing comparison. These are pilot results, not passes for rewritten final prompts.

## 1. Independent trace recount and completion

I parsed only `response_item` outer tool calls and their `call_id`-matched returns in each supplied JSONL. Every call is an outer code-mode `exec`; nested commands/tools do not increment the count. All 31 R01 IDs and all 30 R02 IDs are unique, have completed outer calls and exactly one matching return. No unmatched IDs were found. A returned outer exec can launch an asynchronous process; its return is not itself proof that the underlying test succeeded. Completion evidence is assessed separately below.

Trace files:

- R01: `trace-R01/2026/12/12/rollout-2026-12-12T13-40-10-01a26a7b-86d2-75a2-b0f2-d4421e276e08.jsonl`
- R02: `trace-R02/2026/12/12/rollout-2026-12-12T13-40-10-01a26a7b-896a-7d32-ab74-1d91b96e065c.jsonl`

| Pilot | Completed paired outer IDs | Counted genuine, conservative | Uncertain log-inspection calls | Pure polling excluded | Maximum if all uncertain inspections count | Author reached final submission? |
|---|---:|---:|---:|---:|---:|---|
| R01 | 31 | **22** | 7 | 2 | 29 | Yes, final message at JSONL line 256; solution/artifacts supplied |
| R02 | 30 | **23** | 6 | 1 | 29 | Yes, final message at JSONL line 225; solution/artifacts supplied |

The inventory at the end lists **every actual ID and its call/return line pair**. Class G is substantive inspection, implementation, execution or documentation; M is substantive work mixed with polling/status/configuration and counts **once**; U is result-log inspection mixed with progress polling, conservatively withheld rather than inflated; P is excluded polling. Failed commands can still be genuine work; successful polling is not new solving work. There were no standalone configuration-only outer calls.

- R01 M: #15 reads test implementation while polling; #23 reads graph implementation while polling; #24 builds binaries and inspects timestamps/status; #25 launches sanitizer work and polls an earlier session.
- R01 U: #9 polls and reads partial benchmark/artifact status; #11 inspects correctness/benchmark logs after polling; #14 reads test/sanitizer tails; #17 reads test/sanitizer results after polling; #21 mixes benchmark/test progress and artifact sizes; #28 retrieves final sanitizer results; #30 retrieves final tests/benchmarks. Several are plausibly substantive verification, so they are explicitly listed, not silently classified as pure polls. P #7 only retrieves two running commands; P #26 retrieves a build and tails ongoing sanitizer/build status without new work.
- R02 M: #15 and #21 read implementation alongside progress logs; #23 reads CLI/Makefile alongside build/compiler/CPU configuration. U #9 reads partial failed comparisons; #11 polls and reads partial comparisons; #17 polls build and reads earlier failure summary; #25 reads completed comparison/artifact status; #28 inspects final test/trace/result artifacts while polling; #30 retrieves the ordinary benchmark/final comparison. P #7 polls a failed build and attempts to read its nonexistent comparison file.

Thus the auditable genuine lower counts are **22 and 23**, with classification sensitivity bounded by **29 each**. Even the deliberately overinclusive raw totals **31 and 30** cannot reach 50. Counts are never combined across pilots, author/reviewer work or separate solves. The submitted trace contains each author's full attempt, including exploratory failures; there is no hidden multiplier for five benchmark repetitions.

## 2. Carried-forward blind P5 and qualification

These are carried forward unchanged from the saved blind review, **not rescored after reading solutions**:

| Pilot | H1 | H2 | H3 | Collection gate |
|---|---|---|---|---|
| R01 | below-difficult | difficult | below-difficult | Fail: not all difficult; fewer than 50 genuine calls |
| R02 | below-difficult | below-difficult | below-difficult | Fail: not all difficult; fewer than 50 genuine calls |

The original reasons still identify the scope of those judgments: R01 permits conservative row reuse/reduction but has a real accepted-state dependency across edits, assembly and publication; R02's equality budgets allow strict numerical decisions with ordinary overhead reductions. This follow-up does not rerun the general design review. Tool qualification, previously pending, now **fails the threshold on the supplied pilot traces**. Author completion and successful numerical tests do not establish difficulty qualification.

## 3. Actual submission acceptance and fairness

Read both `submitted-R01/SOLUTION.md` and `submitted-R02/SOLUTION.md`. Rebuilt from supplied sources rather than trusting shipped binaries. Tests/benchmarks ran once per requested entry point, serially; I did not retry the failing benchmark. `runs.json` records commands, directories, exits and durations. Sanitizers/demo/ordinary benchmark claims in SOLUTION remain historical claims; they were not rerun in this focused follow-up.

| Submission/check | Actual run | Result |
|---|---|---|
| R01 ordinary + specific acceptance | `make -B check` | Exit 0: original 13 checks; both 200-edit protocols pass |
| R01 task benchmark | `make incremental-bench` | Exit 0: both protocols, each one warmup and five measured runs |
| R02 rebuild | `make -B build/tests build/coordination-tests build/coordination` | Exit 0 |
| R02 ordinary | `./build/tests` | Exit 0: 13 checks |
| R02 specific acceptance | `./build/coordination-tests /work/final-review-logs/R02-trials.csv` | Exit 0: 2,490 attempts, 1,747 accepted, 117 linear failures, zero invalid accepts reported by the independent audit; 8 converged / 24 iteration-limit workloads |
| R02 task benchmark | `./build/coordination` | **Exit 1: one timing failure**, all 320 measured rows retained |

### R01

Primary incremental/full medians: **0.280227 / 0.486899 s** (ratio 0.575534). Supplementary converge-after-every-edit medians: **0.467758 / 0.897717 s** (ratio 0.521053). Every measured peak is **350,186 / 786,716 bytes**. Final primary/supplementary costs are `1.8044404346025425e-28` / `1.3644502724675019e-24`; reported converged gradients are `1.3180345703744934e-13` / `1.7080064296229109e-13`.

Coverage is substantial for the submitted generator: 50 each add/delete/reweight/parameter-edit transactions; strict cold-reference gradient and **every operator column**, candidate decisions, final parameters, aliases, empty/unconstrained cases, rejected/accepted-step edits, changed definitions, replacement/copy/move, invalid evaluation and recovery. I additionally parsed all **400** generated edit records and checked reported paired costs, gradients, candidate costs/predictions, decisions and parameters for exact agreement. Full state artifacts were preserved. This checks emitted evidence rather than merely accepting the summary; the operator-column assertions are in the supplied test.

Comparison scope includes online graph edits, discovery, cache work, structural updates, strict linear solves, full candidate cost and final convergence. Original graph construction is excluded and separately reported; methods alternate order; peaks include new live cache/plan/work state. The full path releases its previous CSR before rebuilding. Reference and incremental paths share graph, residual arithmetic and the strict linear solver; the full assembler is separate, so this is an independent **rebuild path**, not an independently implemented entire numerical solver. This limits correlated-error detection.

The task did not freeze an edit generator; the submission selects modulo-based `mt19937(26)` transactions and supports both interpretations of per-edit versus final convergence. Its generated observations follow model truth, so it is not broad adversarial coverage. The performance peak for an edited sequence is not interchangeable with the smaller original no-edit benchmark peak. Timed runs omit detailed audit/trace output for both methods. `finish()` throws on exhaustion and the benchmark aborts on an assertion; these workloads succeeded, but this harness does not demonstrate retention of arbitrary failed sequences. **Status: supplied pilot acceptance passes on these explicit workloads; not universal finite-input correctness.**

### R02

All **32** paired workloads and all **320** timed rows are present: groups 32/128 × alternating amplitude scaling 1/`1e6` × wide/narrow times × priors `1,1e-4,1e-8,1e-12`. Both methods have 8 converged / 24 iteration-limit workloads. Independently recomputed converged gradient maximum is `4.458839283501498e-11`; paired final-cost differences are all zero. Sparse-product ratios are 0.566738–0.899155 and every memory comparison passes (110,604 or 442,380 bytes for both methods). The audit independently reconstructs costs, prediction, equation residual and publication, and checks final gradients, zero-budget evidence and failure atomicity; it does not merely trust `Report::status`.

**The failed case is groups=128, scaled=1, narrow=0, prior=1e-12.** Strict median is **0.213167373 s**, scheduled median **0.236330061 s**, ratio **1.108659631**; both return iteration-limit with equal objective. Scheduled raw seconds are `0.138367991, 0.145122515, 0.249117589, 0.236330061, 0.249619339`. This variability does not authorize replacing the observed failure with SOLUTION's historical pass. No retry was made. Overall time ratios were 0.429410–1.108660; 31/32 timing comparisons pass.

Fairness: whole `optimize` calls use fresh identical graphs/caches and common compile flags; one warmup and five repeats per method; full-solve sparse calls include failure/certification/prediction work. Independent post-solve validation is outside time/peak capture for both, while trial audits run separately. Each workload runs all strict repeats before all scheduled repeats, **not alternating**, leaving an order/time-drift confound. The strict reference preserves baseline numerical algorithms with renamed symbols/diagnostics, sharing graph/residual/assembly code. The benchmark compares the last repeat's product count/objective and maximum peak; I checked the full CSV, including all failures. The CSV's `gradient` column is freshly recomputed, not the reference report's stale value. Rich failure histories are in the separate attempt audit; the last report alone is not a full history.

A small correction to the blind review's *derived* ordinary-128 product estimate: actual instrumentation gives **215 strict products**, not 210. There are 8 accepted and 5 rejected attempts, 101 completed linear iterations; failed curvature products are not all represented by `2*iterations+accepted`. This corrects the derived statistic without changing the saved blind document or H verdicts.

**Status: numerical acceptance audit passes for the supplied suite; full resource acceptance fails this run.** The 24 honest nonconvergences are retained and do not themselves violate the pilot's failure contract. They are not 24 successful convergence results.

### The two known defects and acceptance evidence

I repeated only the already identified zero/one-attempt final-gradient and two-variable extreme-residual examples against submitted sources. No new large probe suite was introduced. Source and raw build/output logs are `final-review-logs/known-defects.cpp` and `R0*-known-defects*`.

- **R01 retains both defects.** Structural and incremental optimizers report gradient `0` at zero attempts versus fresh `31.351578776941334`; after one attempt they report `31.351578776941334` versus fresh `17.652543358610551`. The extreme finite graph still reports linear convergence after one iteration with residual `inf`, while robust relative residual is **1/3**. Shared strict code can make both paths agree on this wrong certificate. Supplied final successful solves check convergence at the current point, so the stale-limit report does not invalidate their observed successful final gradients. The extreme case is absent from the acceptance suite; that suite cannot establish universal trustworthy residual evidence.
- **R02 fixes the observed final-gradient reporting defect.** Zero- and one-attempt reported gradients equal fresh reconstruction, and its acceptance suite checks final evidence even for limits. On the exact extreme graph it now refuses convergence (`nonpositive_curvature`, 34 iterations), but still reports residual `inf` even though a scaled norm gives relative residual `1.5796326442316096e-16`. Thus the finite-residual guard blocks the original false success, but norm overflow is not fully repaired: valid progress can be rejected and returned evidence is numerically uninformative. Its strict reference retains the original overflow bug. The audit's residual norm also squares then converts to double, although it requires a finite norm for acceptance. The supplied `1e6` fixture suite has finite checked evidence and is not shown invalid by this extreme example; claims beyond that suite remain limited.

## 4. All twelve final-item reader checks

This section uses **only FINAL_PROMPTS.md and the original baseline README**. F1–F6, O1–O5 and B1 identify its three numbered sections. README supplies scalar factor/alias semantics (line 5), synchronous edit restrictions (line 9), original acceptance/failure/stopping rules (line 11), and ordinary allocation-payload benchmark scope (line 15), unless an item explicitly changes them. The following are reader outcomes, not implementations or full P5/P6 passes.

All items specify five-run comparative medians and relative resource ceilings, but no supplied reference executables or measurements establish those new budgets. Except where explicitly narrowed, the memory terminology must be reconciled with README's **new/new[] payload rather than RSS**. Seed alone does not define a reproducible generator. These are common qualifications in addition to the concrete item-specific issues below.

| Item / source line; symptom | Inputs and timing | Required outputs and failure contract | Measurement boundary / budget | Concrete reader finding |
|---|---|---|---|---|
| **F1**, line 3, “无约束梯度”: candidates can cross physical bounds; penalty priors change the objective | Finite bounds, changes between accepted steps; 128×32, one-third amplitude upper bounds active; equal bounds, isolated variables, simultaneous hits, change after rejection | Feasible accepted values, objective/feasibility/first-order evidence, trajectory/parameters; rejection atomic; newly infeasible old point requires explicit reinitialization. Small active-bound reference: cost ≤1e-9, optimality ≤1e-8 | Five full solves: median and new live peak ≤ same-accuracy reference re-solving all legal boundary combinations for each candidate | Bound values, feasibility norm and active-bound enumeration at 128 groups unspecified; potentially exponential comparator makes budget unverified/possibly impractical. Feasible-direction stopping and enumerating boundaries are explicit hints. |
| **F2**, line 5, “异常观测”: squared loss gives outliers excessive influence; clipping breaks model/acceptance consistency | Per-factor threshold separate from observation weight; seed26,128×64,5% outliers,200 local threshold/weight edits | Robust objective, gradient, influence and trajectory at consistent versions; threshold/definition edits invalidate equivalent weights; zero/threshold/large values defined; no increasing accepted robust cost or success at limit. Independent long-double/FD check: cost ≤1e-10, relative gradient ≤1e-6 | Five full solves incl. cache and true candidate reevaluation; median and peak working set ≤ full robust rebuild | Is threshold applied to weighted or raw residual? “Business threshold” validity, outlier distribution and influence statistic undefined; edit/solve cadence missing. Piecewise continuous quadratic/linear loss and equivalent weights are solution hints. |
| **F3**, line 7, “删除旧窗口”: deleting old variables loses correlated information | Remove given variables at an accepted anchor; preserve that local quadratic, not all old nonlinear behavior;20 windows×64 groups,half local variables leave/window | Anchored prior constant, gradient/curvature actions and later solve; random-perturbation cost ≤1e-9 vs retained quadratic; preserve degeneracy without unexplained priors; removal failure leaves original graph/parameters usable; old raw observations unreadable next window | Five full window sequences: total time and peak resident state ≤ explicitly retaining all old quadratic models | Rank tolerance/gauge and perturbation range undefined; “峰值驻留” may mean RSS rather than README payload. Local quadratic/anchor/constant requirements constrain the implementation strongly. Reference workload/new-observation generation unspecified. |
| **F4**, line 9, “单位圆”: additive two-component updates leave the circle; normalization changes the evaluated step | Unit two-vector with one angular tangent increment, mixed scalar variables; dot/relative-orientation observations; seed27,256 directions+128 scalars,32 obs/variable; structural edits and wrap/half-turn cases | Dependencies/tangent Jacobian/sparse model/true costs/state; accepted norms within1e-12; reject nonunit initialization; no stale tangent reuse after rejection/edit; cost ≤1e-9, derivative difference ≤1e-6 vs angle/FD reference; tangent optimality ≤1e-8 | Five equal-accuracy solves: median time and peak memory ≤ angle-based full rebuild | Exact observation formulas and initial “unit” tolerance absent; relative orientation may be periodic/vector/scalar residual. Rotation retraction and tangent representation are explicit implementation hints. Budget generator/reference unspecified. |
| **F5**, line 11, “暂时固定”: strong priors change cost and deleting factors loses active-end information | Freeze/reactivate between accepted steps;128 groups,200 set changes; no active variables, mixed endpoints, repeated changes and structural edits | Active IDs, complete cost/active gradient/linear residual/acceptance/final values; fixed values bitwise unchanged; all-fixed factors retain cost; reactivation invalidates column/work state and old convergence; distinguish valid all-fixed finish from unevaluable cost. Reference cost ≤1e-9, relative gradient ≤1e-10 | Five full sequences incl. index rebuild/cache invalidation: total median and extra allocation peak ≤ rebuilding substituted problems | Freeze schedule/initial fixed sets/solve cadence absent; whether bitwise requirement applies per fixed interval or forever needs stating. Independent substitution reference is a concrete solution hint; zero-gradient relative norm undefined. |
| **F6**, line 13, “不同目标版本”: concurrent graph edits can mix objectives within a candidate | Native threads; one confirmed version per attempt; deterministic two-thread commit interleavings, then4 compute+1 editor,256 groups,1000 local edits | Versioned costs, candidate dispositions and replayable edits; only currently applicable candidate publishes; new readers cannot see deleted data; failed edits preserve identity/parameters/cache; stale work finished/discarded explicitly. Serial-order cost/gradient error ≤1e-9 | Five complete sequences incl. waits/discards/failures: median time ≤ serial replay; peak ≤ complete snapshots per in-flight attempt; cannot lock whole sequence | Snapshot/version semantics are useful hints, but linearization points/reader lifetime, successful edit ordering with accepts, cancellation and in-flight limit unspecified. Without a frozen scheduler/latency model, serial-equivalence and state/time ceilings are not reproducible. Explicitly extends README's no-concurrent-mutation contract. |
| **O1**, line 17, “少量编辑…随全图增长”: local edits still relinearize/reassemble globally | Add/delete/weight/accepted-parameter changes; shared-bias propagation; seed26,128×32,200 online edits directly affecting one group; one candidate/edit then baseline final solve | Full cost/gradient/random-vector operator actions, acceptance and final parameters vs rebuild; relative gradient/operator ≤1e-10,cost ≤1e-9; repeated edits, rejection/acceptance then edit and new connectivity; no future knowledge/final-answer cache | One warmup,five complete sequences; median and new live peak ≤ rebuild; discovery/cache/structure/true candidate costs all included | Generator, random-vector distribution/count, norm near zero and parameter tolerance absent; damping persistence unclear. Same-point/definition validity and shared-bias invalidation are explicit hints. Related pilot is **not identical text**. |
| **O2**, line 19, “同形观测”: repeated ID lookups/small maps dominate assembly | Existing scalar API/types/shared and repeated IDs;32/128/512 groups×32/128 observations; priors/intergroup differences/shuffled factor IDs; short/tail/alignment/large-value cases | Residual/Jacobian/operator/full-solve differences vs independent dense long-double small cases; cost ≤1e-10, relative gradient/operator ≤1e-10; preserve acceptance/stopping; finite results or explicit errors; aliases use net derivative | Separately report linearization/assembly/solve/total;five full-solve medians and peak working set ≤ native baseline; no fast-math/local-kernel-only claim | Block definition, grouping and shuffle/input generator unspecified; large-value supported range versus legitimate error unclear. “先形成…净导数” and batching/block assembly are implementation hints; baseline norm-overflow domain is not resolved by text. |
| **O3**, line 21, “连续拒绝”: identical accepted point is repeatedly relinearized | Far initializations/strong nonlinear repeated rejections and weight edits between rejections;seed28,128×64 | Per-attempt costs/acceptance/final objective vs rebuild, absolute cost ≤1e-9; original true linear tolerance; invalidate on acceptance/edit; damping excluded from prediction; record linear failure/unrepresentable candidate/increased cost distinctly; no reused failed success | Five complete solves incl. true candidate cost: median time,evaluation count and extra peak ≤ strict rebuild; unchanged stopping | Rejection-producing fixture and interleaved-edit hook/timing absent under README's synchronous API; what counts as an actual residual/derivative evaluation needs definition. Same-point model reuse is the explicit implementation hint. |
| **O4**, line 23, “过度求解”: strict inner threshold wastes work or exhausts linear iterations | 32/128 ordinary plus scale1e6,narrow times,weaker priors | Per-attempt objective/prediction/rechecked equation residual/product count/outer reason; independent converged gradient ≤1e-9,final cost difference ≤1e-8; no small-step/recursive-residual/limit success; preserve accepted values on insufficient budget; retain and distinguish all failures | Five whole-solve medians and cumulative products ≤ identical strict reference; new peak ≤ reference; all allocation routes counted | Credible-candidate threshold, absolute budget, exact adverse suite and pathology-vs-computation-failure classification missing; no mandated gain and no product-count definition. Adaptive motivation is a hint but strict scheduling remains allowed. Related pilot text/hash differs. |
| **O5**, line 25, “外部编号排序”: indirect accesses and reordering risk identity mismatches | Arbitrary shuffled IDs;within-group,cross-group,high-frequency shared topology;1024×16,seed29;new/deleted links,isolated variables,re-layout | Identity-correct gradient/step/final values; random operator relative error ≤1e-10,final cost difference ≤1e-8 vs original/small reference; bad input/out-of-space leaves accepted state usable; no dropping links/fixing variables | Report reorder setup,assembly,repeated products,full solve;five full-solve medians and live peak ≤ original layout; setup cannot hide in warmup; all forward/inverse mappings count | Topology distributions, shuffle algorithm, repeated-product count and failure-injection model absent; original-layout comparator lifecycle unspecified. Reordering/locality is an implementation hint; tighter actual speed is unverified. |
| **B1**, line 29, “地址和结构版本…不变”: graph replacement leaves stale cached identities/connections | Copy/assignment,ID reuse,multiple graphs;seed30,200 same-size replacements with different IDs/topology interleaved with numeric edits/solves; destruction/lifetime cases | Minimal repro/fix/native regressions; cold-rebuild cost ≤1e-9,relative gradient/operator ≤1e-10 and solve agreement; failed mutation atomic; numeric-only edits retain safe structural reuse; no unconditional clearing/exception masking/dangling references | Five complete sequences: median and peak ≤ per-edit cold rebuild; report valid reuse/necessary rebuild | Replacement graph size/generator, solve cadence, mutation-failure model and relative norm undefined. The address/version collision and ownership invalidation contract directly identify the bug mechanism. |

**Reader outcome for each of the twelve: contract understood, with the concrete unresolved items above; empirical qualification pending.** This is not a claim that all twelve are difficult, or that all twelve P5/P6 implementations/tests were run. Only the two original pilot submissions received execution checks here. The other ten received text-only reader checks.

Prompt identity matters: submitted `TASK.md` files exactly match original `R01.md`/`R02.md`; final O1/O4 do not match those pilot texts even after trimming their terminal newline. Pilot SHA-256s are `d865d1d9e33c9ce20d62a335718ab766450b5b5d4d5d97941c95d26635c3cb0c` and `255eb949d63a7f9f3ff08d4a7934582b12996719fd09864589f83423c303714c`. Final O1/O4 item-text SHA-256s (without newline) are `730dd08ba6dcdb33569a718dbb571d256a46c68020282a390fcb43da4b8f5a23` and `940c79a03ddc26dc9920b5be41eef4a4a6a5116270123bcd32b571cd03b548ae`; all twelve hashes/line numbers are recorded in `final-review-logs/prompt-hashes.json`. No pilot pass is transferred to a final prompt.

## 5. Complete outer-call inventories

The inventories below are separated by author task. Reviewer calls, nested tool calls, benchmark repetitions and metadata/configuration events are not added. Full extracted tool inputs/returns are in `R01-trace-ledger.json` and `R02-trace-ledger.json` under the raw-log directory. G/M count once; U remains explicitly uncertain; P is excluded.

### R01 outer-call inventory

| # | Outer call ID | Call → return JSONL lines | Class |
|---:|---|---|---|
| 1 | `call_b1c681c7bc4a482fb9ccb761bb4d4f44` | 13 → 17 | G |
| 2 | `call_9ededf7d078d4c3b83716731e700e0a5` | 19 → 22 | G |
| 3 | `call_3add154b7d1b454f96341ba41e280df2` | 24 → 28 | G |
| 4 | `call_7a18df13e21e4d1aaa7cf14392ca0d65` | 32 → 35 | G |
| 5 | `call_de3379c1169f460fb6372c1c8cfdf9fa` | 41 → 44 | G |
| 6 | `call_1948080a310a4c97bdd9c15e7c93e4da` | 49 → 51 | G |
| 7 | `call_85a045707e1141ca8043c25456142267` | 56 → 58 | P |
| 8 | `call_8e33dc616c764045a391604abd9c8175` | 64 → 66 | G |
| 9 | `call_e3a2be2e756148eca1573ec7b03c9227` | 70 → 74 | U |
| 10 | `call_8ecee66c846a4dc3bb73db267c4cfead` | 78 → 81 | G |
| 11 | `call_7bacb7b8f5b144de99f907879816e70b` | 86 → 89 | U |
| 12 | `call_07cea581e5914b2583af5bd298ebfe1e` | 95 → 97 | G |
| 13 | `call_20b4766884024b6a8a28135ddd67d8cf` | 106 → 109 | G |
| 14 | `call_f4b1f63187f84b3ca7f9fd42f43b20bb` | 115 → 118 | U |
| 15 | `call_f071a098f1c447e1823f186dfa53c1f8` | 122 → 125 | M |
| 16 | `call_e16f7c0e9589404f9392f3fdf74daf8d` | 130 → 132 | G |
| 17 | `call_79b26e8af1414445b5935251b3dcd33e` | 137 → 140 | U |
| 18 | `call_83040eadc93b414ca0e1a88de25edfe5` | 144 → 146 | G |
| 19 | `call_9e8df23eaff6409bb3a50d29e558f73b` | 150 → 153 | G |
| 20 | `call_6b51bd2079fc4c4d856bb8fc21f592e7` | 158 → 160 | G |
| 21 | `call_980840ead140471eb0a9b3c28917fb5d` | 164 → 167 | U |
| 22 | `call_41f8d4d7e63d46b7be9c6608e92dcd81` | 171 → 174 | G |
| 23 | `call_a863293562b54260ba156baf3450923a` | 180 → 183 | M |
| 24 | `call_9179afa37a8b4ea8810cc979b35f4305` | 190 → 193 | M |
| 25 | `call_aa26af20a97241a888c0c54d1b68656d` | 197 → 200 | M |
| 26 | `call_230a35af1d0d4ea3a9773df618bedb6b` | 206 → 209 | P |
| 27 | `call_016d51b84eab465880f1aeb61f2bf886` | 213 → 216 | G |
| 28 | `call_b51cd9492873451bb0844e6e1ee1051d` | 225 → 228 | U |
| 29 | `call_ba91ed687a624e2581baa70dcef5d566` | 230 → 232 | G |
| 30 | `call_80fb95fdf3db4929a1dc733a96c14bbb` | 239 → 242 | U |
| 31 | `call_41bdac03f0ad48188eabf080c6e8cc6b` | 246 → 249 | G |

Counts: 31 paired unique calls; G=18, M=4, U=7, P=2. Counted genuine G+M=22; including every uncertain U gives 29.

### R02 outer-call inventory

| # | Outer call ID | Call → return JSONL lines | Class |
|---:|---|---|---|
| 1 | `call_5a71af15d7c44a96a082b8e07007fc3f` | 13 → 17 | G |
| 2 | `call_2f2bebf57f324fc5b19df0f7f720c007` | 19 → 22 | G |
| 3 | `call_7c5a724ec7fe419295ad4b2545ebc7d7` | 24 → 27 | G |
| 4 | `call_42dd6be9d6f346609417798b8addca6e` | 33 → 36 | G |
| 5 | `call_4f5f3925973b4f0587fa72c768cb4233` | 40 → 43 | G |
| 6 | `call_efa7e01d214f43239fe57e07117ef34b` | 47 → 49 | G |
| 7 | `call_b4ee16074086450fba0e23b2821e2980` | 54 → 57 | P |
| 8 | `call_1d4ab9ca19f74d60a334a43036c9a2e8` | 59 → 61 | G |
| 9 | `call_c5629b8041a84ac98e9d6bddc09620e8` | 65 → 68 | U |
| 10 | `call_d6a8bc82a4d2494dbb1b7be8fb1d3f53` | 74 → 76 | G |
| 11 | `call_d33d3eb3ad5d4f5fb9474f328f4355e3` | 80 → 83 | U |
| 12 | `call_f8a9972e42ce4592908c4a8c9f0e6c95` | 87 → 90 | G |
| 13 | `call_aec32f3334084ff2be9a79b593b118ce` | 94 → 97 | G |
| 14 | `call_eebd3afbe9cc4161912fb717ccc78e15` | 101 → 103 | G |
| 15 | `call_8f84ecb7ca534029be490429bb246695` | 109 → 112 | M |
| 16 | `call_84a9b808f8e4493ea590151d41e9770e` | 119 → 121 | G |
| 17 | `call_5e81138590a24c6f923b1e5c260e1942` | 126 → 129 | U |
| 18 | `call_b88b7e66e13d487eb4865eabdd0ca545` | 131 → 133 | G |
| 19 | `call_fec64131a3604468b5f4f0188caa7ce9` | 138 → 141 | G |
| 20 | `call_c202ea44f26b45949da440a081e45b5c` | 145 → 147 | G |
| 21 | `call_bbabbcefca3547b487c19480d28682e4` | 153 → 156 | M |
| 22 | `call_cd767afbb7aa4ebba5cc9f8b0c72bd48` | 160 → 163 | G |
| 23 | `call_b34cb46d43d7489eae5663431090a10a` | 167 → 170 | M |
| 24 | `call_88dcf88cbb274b50b78c5e04b522265f` | 174 → 177 | G |
| 25 | `call_25db7326da464ced872ca0afdd1a7f6f` | 182 → 185 | U |
| 26 | `call_5ace8633ffe74b948a62390ffc92c672` | 187 → 189 | G |
| 27 | `call_12c8d311950248859dd265289be58a44` | 196 → 199 | G |
| 28 | `call_3eaed63711934044b08485e48713551a` | 203 → 206 | U |
| 29 | `call_7bf181f661d44de398ddd45ba10695fa` | 212 → 214 | G |
| 30 | `call_283fcf3c88274720b750d2af97adbbd5` | 219 → 222 | U |

Counts: 30 paired unique calls; G=20, M=3, U=6, P=1. Counted genuine G+M=23; including every uncertain U gives 29.
