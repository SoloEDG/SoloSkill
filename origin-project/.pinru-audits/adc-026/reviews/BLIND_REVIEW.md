# Blind review of the frozen baseline, R01 and R02

Reviewed 2026-12-12. Role: independent reviewer; no implementation changes. I read README and both tasks before inspecting implementation. No author analysis or proposed solution was supplied or read. `src/analysis.cpp` is the baseline's structural-analysis implementation, not an author difficulty analysis. Builds went into `build/`; focused probe source/binary and raw benchmark output went into `/tmp/`. This report is the only review document added to the workspace.

The contract readback below uses **only task text and README**. Implementation observations and reviewer-proposed approaches follow separately. Each task occupies a single physical line, so task citations identify line 1 plus the quoted clause.

## 1. Independent contract readback

### Shared contract

- Inputs are scalar variables with stable integer IDs and exponential, difference and prior factors. Weights must be strictly positive and finite. The objective is half the sum of squared residuals; repeated variable IDs in a factor have their derivatives combined. The regression fixture has group-specific amplitude/exponent variables, one shared bias and neighboring amplitude constraints. [README.md:5](README.md#L5), “同一残差中重复变量的导数先合并”.
- Available graph edits are `add_variable`, `set_variable`, `add_factor`, `remove_factor`, `set_weight`. Structural and numerical versions differ; simultaneous mutation during a synchronous solve is forbidden. Ordinary graph copying/replacement is currently allowed, but stronger object-generation cache guarantees are explicitly unresolved. [README.md:9](README.md#L9), “缓存边界的更强对象世代契约保留待研究”.
- Default linear solve is diagonally preconditioned CG for `(H + lambda I)d = -g`, with true equation residual checks. Default thresholds are gradient infinity norm `1e-9`, linear relative residual `1e-10`, initial damping `1e-3`, and 100 outer attempts. Acceptance uses the **undamped** model prediction: positive actual decrease and ratio `>1e-4`; ratio `>.75` reduces damping by `.3`; rejection multiplies damping by `4`, linear failure by `10`; damping is bounded to `[1e-14,1e12]`. Only accepted values are published. Nonfinite current residuals are explicit errors; rejection/nonfinite candidates leave parameters unpublished. Only a sufficiently small current gradient establishes convergence; exhaustion means `iteration_limit`. [README.md:11](README.md#L11).
- Environment is C++20, standard library/native CPU, default O3 without fast-math; no Ceres, Eigen or ready-made nonlinear optimizer. [README.md:3](README.md#L3).
- Memory is **additional live allocation payload**, not cumulative allocations or RSS. Original graph construction precedes measurement; new plans, assembly, work vectors and candidate parameters count. Ordinary C++ `new/new[]` payload is counted, excluding allocator metadata, stack and code; alternative allocation paths must also be accounted for. Construction, editing transactions and solving are reported separately. Reference comparisons use the same workload, objective, stopping conditions and compiler flags. [README.md:15](README.md#L15).

### R01

**Observable symptom.** A local observation edit still causes all residual/Jacobian evaluations and numerical-system reconstruction: “只改变一个局部观测仍支付整图线性化成本” ([R01.md:1](R01.md#L1)). The requested capability is incremental linearization and solving after local edits, not merely a cache of completed answers.

**Allowed inputs.** Addition, deletion, weight changes and parameter changes: “覆盖增加、删除、改权重和参数变化”. The performance sequence starts from `regression(128,32)`, uses seed 26 for 200 edits, each affecting one group. The text does not narrow general correctness to only exponential factors; the shared README factor types and alias semantics therefore remain relevant. No concurrent edits during a solve. Final-answer caching and offline solution of the entire sequence are prohibited.

**Correct outputs.** For each edit, deliver cost, gradient, system operator, candidate acceptance outcome and final parameters against an independent full-rebuild reference. Operator/gradient relative difference is at most `1e-10`; true-cost absolute difference at most `1e-9`. Quote: “交付每次编辑后的成本、梯度、系统算子、候选接受结果和最终参数”. No separate parameter-error tolerance is supplied. Numerical reuse must refer to the same parameter point and residual definition, not merely identical graph structure. Deleted terms must leave all three of cost, gradient and system. Empty rows/unconstrained variables require deterministic behavior.

**Rejection/recovery.** Repeated edits, rejection after an edit and editing after an accepted step must not retain stale contributions: “重复编辑、编辑后拒绝步及接受步之后再次编辑不能继承过期贡献”. Rejected candidate values must not become the cache's accepted parameter point. The original objective and linear/outer stopping conditions cannot be relaxed. README's error, rejection and damping rules apply.

**Measurement boundary and budget.** Each edit is followed by updating the linearization at the currently accepted values, then one candidate attempt, followed eventually by solving under the original stopping conditions: “每次先在当前接受参数处更新线性化，再完成一次候选尝试，最后按原停止条件求解”. One warmup, five complete edit/solve runs; median total elapsed time **no greater than** a full-rebuild reference with the same flags. Additional live-allocation peak also **no greater than** reference. Identification of affected data, cache maintenance and full true candidate evaluation are explicitly inside the comparison: “比较必须包含受影响范围识别、缓存维护和真实候选评价”. README's memory accounting applies. There is no minimum percentage improvement and no per-edit latency ceiling.

**Ambiguities that prevent an exact executable contract.**

1. A seed is not an edit generator. PRNG, edit-type distribution, factor/variable selection, magnitudes, inserted observations, ID reuse and valid deletion rules are absent. “One group” is unclear for the shared bias and intergroup difference factors. These affect both propagation and runtime.
2. “最后” can mean one final solve after 200 single attempts or a full solve after each edited attempt. Damping persistence between attempts/edits, pre-solving the starting graph and whether each edit must actually be applied to the reference's own current values are unspecified.
3. No norm or zero-reference denominator is given for relative gradient/operator error. Comparing stored matrices, all operator actions and a few test vectors are different contracts. No acceptance-boundary tie policy or final-parameter tolerance is given.
4. “Same parameter point” could mean the whole global vector or the dependency values of the residual. Local reuse normally means the latter, but the text should say so. It does not require sublinear dirty-set identification or incremental updates of every system entry; a full scan/reduction remains available.
5. “Empty row” could mean a zero Jacobian, an isolated variable/system row, or no factors. Determinism is required, but the exact desired result is unspecified. A constant nonzero residual with zero gradient is stationary under README's rule.
6. Editing transactions must be separately reported under README, while R01 says “总耗时”; whether that total includes applying graph edits, sequence generation, verification, trace output and cache initialization is not fully stated. Cache storage must not be moved before the measurement boundary to escape counting. Peak aggregation across five runs is unspecified.
7. “Independent reference” does not say whether sharing residual evaluation or the strict linear solver is allowed. Graph replacement/lifetime behavior remains unresolved in README and cannot silently be assumed solved by this task.

**Solution hints already present.** “只复用仍属于同一参数点和残差定义的数值”, removal from all aggregates, and the explicit rejected/accepted/edit sequences name the main cache invariant and lifecycle tests. README also names the available module responsibilities and version mechanism. These hints reduce discovery work; the label “困难” is not evidence.

### R02

**Observable symptom.** A uniformly strict linear residual threshold may waste work far from the solution, and failures on ill-conditioned cases consume iterations. Uniformly loosening it may change acceptance/convergence: “把阈值统一放宽又可能改变候选接受和外层收敛判断” ([R02.md:1](R02.md#L1)). This is a stated motivation, not a measured baseline result.

**Allowed inputs.** The ordinary 32- and 128-group regression cases, plus controls involving some variable scales differing by `1e6`, times concentrated into a narrow interval, and progressively weaker priors. README supplies 32 observations/group for the standard benchmark. Positive finite weights still apply; a prior cannot simply be assigned zero weight through the stated interface. Dense unmetered matrices and ready-made nonlinear solvers are disallowed.

**Correct outputs.** Separately report true objective, predicted decrease, true linear equation residual, internal work and outer stop reason: “分别输出真实目标、预测下降、线性真实残差、内部工作量及外层停止原因”. Independently check final gradient and residual evidence. Every claimed convergence must meet the original gradient infinity threshold `1e-9` and have no invalid accepted steps. Final objective difference from the strict complete reference must be at most `1e-8`. The text says objective difference, not parameter equality or identical intermediate steps.

**Rejection/recovery.** The existing objective and acceptance semantics remain. Recursive residual, small step or iteration exhaustion alone cannot establish convergence. If a credible candidate cannot be formed within budget, explicitly report nonconvergence and publish no invalid parameters: “无法在预算内形成可信候选时须明确返回尚未收敛”. Retain failed runs and stop reasons, not only easy/successful cases. Already accepted valid parameters need not be rolled back when later attempts fail.

**Measurement boundary and budget.** Five-run median **whole-solve** elapsed time and cumulative sparse multiplication count must each be no greater than the existing strict reference at identical initial values, objective and outer stop conditions. Peak new state must not exceed reference. README supplies one same-size warmup and allocation-payload accounting. “五轮中位整段求解耗时及累计稀疏乘法量均不得高于” provides relative ceilings, not an absolute deadline, iteration cap for a new policy, or mandatory improvement percentage. “整段” rules out timing only the linear kernel while excluding additional outer attempts and evaluations.

**Ambiguities that prevent an exact executable contract.**

1. The scale transformations, variable subset, narrow time interval, prior-weight schedule, initial values and whether stressors are combined are missing. Rescaling coordinates while preserving an objective differs from changing physical parameters/data. No reproducible hard-case suite exists in the text.
2. “Credible candidate” lacks a numerical inner accuracy condition. R02 strongly suggests changing linear accuracy is permitted, while README describes strict residual checking. The outer `1e-9` criterion is explicit; a replacement inner acceptance certificate is not.
3. “Within budget” provides only reference-relative resource caps. It does not specify how early failure is authorized. The `1e-8` final-objective comparison appears unconditional, but its application to failed reference runs or early nonconverged returns is unclear. An algorithm that immediately returns nonconverged is **not** a complete solution under the unconditional reading.
4. Is the sparse work count a call count, traversed nonzeros, or operations? Does it include true residual checks, prediction products and independent verification? Are count and memory ceilings per workload/run or aggregate? These cannot be inferred from the timing-median wording.
5. Final gradient verification, per-attempt reporting/streaming and reference instrumentation need the same measurement boundary. No numeric relative/absolute residual-evidence tolerance is supplied. Strict reference failures must remain in the comparison.
6. It is unclear whether README's exact damping-update policy must remain or only its objective/acceptance and outer stop rules. Strict unchanged damping is a conservative legal interpretation.

**Solution hints already present.** The task identifies oversolving, warns against globally relaxed tolerances and specifies true-residual evidence. That points directly toward adaptive inner accuracy, residual certification and failure handling. It does not require those particular solutions, nor require a reduction in multiplication count.

## 2. Attempt to disprove difficulty with complete simpler approaches

These are reviewer designs, not implemented submissions. I include the whole correctness lifecycle and budget obligations; I do **not** claim unmeasured resource compliance. Missing workload/boundary definitions prevent anyone from demonstrating full task qualification as written.

### R01: memoize rows; rebuild aggregates in ordinary batches

The simplest serious approach is not a decremental normal-matrix algorithm:

1. Retain a compact row record per live factor: factor identity/definition, residual, combined derivatives, and the values or change stamps of its referenced variables. Compare definitions/values at the edit boundary; a full factor scan is allowed. Additions create records, deletions remove them, weights invalidate the corresponding record, and parameter edits invalidate every dependent record. Do not rely on the global structure version for numerical validity. Replacement can conservatively invalidate everything rather than requiring a sophisticated generation scheme.
2. Refresh just invalid row evaluations. Reassemble cost, gradient and sparse normal matrix from the live row records in deterministic factor/variable order. This avoids subtraction drift and stale deleted terms. Maintain explicit zero diagonals for unconstrained variables; positive damping gives their zero update when their gradient is zero. Coalesce aliased derivatives before accumulation. Rebuilding structural analysis on structural edits is legal.
3. Use existing `solve_linear` and `assess` for the strict step and full actual candidate cost. Do not linearize trial values into the accepted row cache. A rejected/failed candidate leaves accepted records intact; an accepted step invalidates rows whose dependent values changed, potentially **all** rows because of the shared bias. The next edit cannot reuse their old values. After the edit sequence, continue the same strict outer loop and damping policy to the original stop condition.
4. Compare per-edit evidence with a separate cold rebuild and retain all failure/acceptance outcomes. Use bounded/streamed diagnostics rather than keeping a full history of matrices in measured memory. Preserve baseline summation order where possible; define the missing error norms before declaring equivalence.

This covers all edit classes and acceptance lifecycle without maintaining reversible matrix updates. It does not batch 200 edits into one: every required intermediate candidate remains. “Normal batching” here means gathering dirty rows for **one** edit and reducing all current contributions once. Doing only the final full solve or postponing intermediate checks is incomplete.

It is permitted because the task asks for “增量线性化与求解能力” and same-point reuse, but never requires only local **assembly**, sublinear identification, or reuse across a global accepted parameter change. Dependency-local reuse needs the textual ambiguity above resolved. Full aggregate reconstruction can use compact sorted storage rather than simultaneous per-entry tree nodes. Compact records/structure and scratch reuse are ordinary ways to offset row-cache memory; all must be metered.

**Budget challenge, not a handwave:** retaining rows on top of the baseline's maps and plan may exceed its memory peak. After accepted steps most rows may need reevaluation, so cached evaluation alone may not improve elapsed time. A complete qualifying implementation must fit compact state under the measured reference peak and pass the actual edit sequence; it cannot exclude cache initialization or candidate cost. I have not established that empirical result. Conversely, the current text gives no reason that expensive subtraction/update machinery is necessary. Purely calling unchanged `optimize` after edits would not deliver the requested incremental capability.

### R02: keep strict numerical decisions; remove routine work overhead

The resource constraints permit equality, so first try the existing strict PCG and outer decisions, with full diagnostics and ordinary scratch-buffer reuse:

- Retain the same stopping checks, damping, true residual calculation on every linear iteration and full `assess` acceptance. Use the exposed `LinearResult`, `Trial` and `Csr` interfaces to observe evidence; a thin driver can report data currently discarded by `optimize`.
- Reuse the two multiplication-result buffers within a linear solve, overwrite them in the same arithmetic order, and reuse other bounded scratch without retaining an extra history. Existing CG simultaneously holds both product vectors; reusing these buffers does not inherently require more peak payload. Avoid introducing a separately stored diagonal array unless its memory fits.
- Count **all** sparse products and internal iterations, stream per-attempt objective/prediction/residual/reason, and independently check final values. When the last allowed attempt accepts, compute evidence at those final values instead of relabeling the previous gradient. Retain nonconverged runs. Make finite-safe residual certification explicit rather than copying the baseline overflow bug described below.
- Run the full specified standard and adverse suite, using identical diagnostics/check boundaries on the strict reference. No early exit merely to win timing and no successful-run filtering.

This is a complete semantic route under a reading that permits unchanged strict accuracy. It keeps candidate decisions and final objective unchanged in the normal finite regime, leaves multiplication counts equal, and can reduce allocation overhead without adding peak vectors. Final verification and finite-safe checks also cost work and must be budgeted. Timing improvement is a hypothesis requiring measurement, not a guarantee. Undefined pathological fixtures and the defective extreme-input reference prevent certification today.

The task's motivating word “协同” might intend an adaptive policy; it never says strict accuracy is forbidden or mandates fewer products. If adaptive coordination is an essential output, specify it or a strict work-reduction target. Merely loosening `Options::linear_tolerance` is not a complete correct alternative: it does not establish candidate credibility, final objective agreement, hard-case progress or memory/time compliance.

## 3. Separate H1 / H2 / H3 judgments

“Below-difficult” means the draft does not establish that dimension as difficult. It does not mean implementation is trivial or that a resource-compliant submission has been produced. “Pending” is not a pass.

| Task | H1: hard interacting reasoning | H2: real cross-module correctness dependency | H3: difficult correctness-affecting design tradeoffs |
|---|---|---|---|
| R01 | **below-difficult** | **difficult** | **below-difficult** |
| R02 | **below-difficult** | **below-difficult** | **below-difficult** |

**R01 H1 — below-difficult.** The strongest interaction is “编辑后拒绝步及接受步之后再次编辑不能继承过期贡献”. A per-row validity key, accepted-state-only cache, conservative invalidation and deterministic full reduction handle this using standard invariants. The text does not force simultaneous local matrix maintenance, rollback of speculative contributions and numerical drift control. The memory/time feasibility is pending; a completed fixed benchmark might rule out this simple route and change the rating. “200 edits” alone does not establish hard interacting reasoning.

**R01 H2 — difficult.** The substantive dependency is “删除贡献必须退出目标、梯度及系统” combined with same-point reuse after acceptance. A weight edit changes numerical data without structural change; an accepted shared-bias change dirties rows across groups; deletion must affect both the model and true objective. Thus graph edit/identity state, residual dependency analysis, numerical assembly and acceptance publication must agree on the same accepted graph state. Locally correct caches can otherwise yield a globally wrong accepted step. This is a real correctness dependency even under conservative reconstruction, not a count of source files. It is the strongest supported difficulty dimension of R01.

**R02 H1 — below-difficult.** “均不得高于” allows equality, and “所有声称收敛的例须达到原梯度无穷范数1e-9” allows retaining the strict numerical decisions. Reporting plus buffer reuse does not introduce a hard interaction between inner forcing policies and nonlinear acceptance. Hard conditioning is named but not specified or demonstrated as requiring algorithmic redesign. If strict behavior plus ordinary overhead reduction cannot qualify on a fixed suite, reassess; that evidence is absent.

**R02 H2 — below-difficult.** “保持现有残差目标和接受语义” identifies a real interface between linear solve and acceptance, but `LinearResult`, `assess` and the existing outer loop already supply that boundary. The simple route preserves it. Propagating diagnostics and independently checking final state is cross-layer work, but the draft does not force difficult simultaneous changes to multiple modules' correctness contracts. An adaptive policy would create a stronger dependency; that policy is not required by the numeric budgets.

**H3: explicitly test two complete strategies, not a speed/memory comparison.**

- **R01 strategy A:** row memoization plus full deterministic reduction, as above. Its correctness responsibilities are complete dependency invalidation, live-set filtering and accepted-point ownership. It never subtracts old matrix terms.
- **R01 strategy B:** maintain row contributions and aggregate cost/gradient/system incrementally. Remove old contributions before edits, add refreshed ones, track live structural occupancy including zero rows, and keep candidate evaluation separate. After accepted parameter changes refresh all affected factors, including globally affected rows. To be complete under tight tolerances, control cancellation/drift with stable accumulation and bounded rebuilds, which must themselves be metered. Its additional responsibilities are correct subtraction, structural tombstone handling and accumulated-error control.

These are two defensible semantic strategies with genuinely different correctness responsibilities. However, the task does not force B, and A removes most of the difficult tradeoff. Their relative resource feasibility is not established. Therefore H3 is **below-difficult**, rather than awarding difficulty simply because an intricate alternative exists. Empirical budget qualification for either remains pending.

- **R02 strategy A:** keep the strict solver and decisions, reuse scratch, report/verify all required evidence. Responsibility is preservation of the original equation tolerance and acceptance semantics, including finite-safe evidence and honest failure reporting.
- **R02 proposed strategy B:** adaptive inner tolerance with true-residual certification, unchanged objective-based acceptance and eventual strict checks. This would add correctness responsibilities for defining candidate credibility, coordinating inner failure with outer damping, preventing false convergence and achieving final-reference objective agreement. **As drafted, B cannot be endorsed as a complete budget-compliant strategy:** no forcing policy, fallback budget or adverse suite is specified, and a strict fallback can exceed the cumulative-work ceiling. Listing “adaptive CG” and “better preconditioning” is not two demonstrated complete strategies.

R02 consequently fails the requested two-complete-strategy evidence threshold for **difficult** H3. Strict scratch reuse remains a simple route, so the draft's H3 rating is **below-difficult**; whether a strengthened adaptive task would meet H3 is pending. A pure comparison of faster/more-memory versus slower/less-memory is not used for either rating.

**Tool-count qualification: pending for both tasks.** No qualification rule is available. Commands run, source files, tools and terminology are not proxies for difficulty.

## 4. Baseline tests, probes and material defects

Environment: Debian g++ 12.2.0; normal Makefile O3/C++20 flags. No source was changed. `rg` and `git` were unavailable; file discovery used `find`. All baseline source, public header, tests and benchmark were inspected. No external solution or Ceres implementation was consulted.

### Baseline results

- `make check`: **passed**, 13 checks, final test cost `1.76472e-24`.
- `make sanitize`: **passed**, 13 checks with ASan/UBSan, cost `1.76558e-24`.
- `make bench`: **passed** on ordinary workloads. A subsequent standalone benchmark run, after compilation/sanitizer work completed, produced the values below. They are local observations, not comparative performance qualification.

| Groups / observations per group | Median seconds, five runs | Additional live peak, every run | Status, every run | Accepted steps / linear iterations |
|---|---:|---:|---|---:|
| 32 / 32 | 0.002933509 | 110604 bytes | converged | 5 / 39 |
| 128 / 32 | 0.028108956 | 442380 bytes | converged | 8 / 101 |

Final ordinary costs were `1.249957108599664e-20` and `9.575895706815981e-19`. Source inspection gives `2 * linear_iterations + candidate_assessments` products for these successful runs (83 and 210), including prediction products. This is a derived call count, **not** an existing benchmark counter or measured nonzero-operation count. Warnings were about misleading indentation; no sanitizer finding was observed.

### Focused defects and boundary checks

1. **Material: final gradient report can be stale or zero without evaluation.** In `src/acceptance.cpp:9-11`, gradient is measured before an attempted step and never refreshed after a last accepted step at the limit. Probe: `regression(1)`, `max_iterations=1` returns `iteration_limit`, accepts one step, reports `31.351578776941334`, but independent final linearization gives `17.652543358610551`. With zero attempts it reports gradient `0`, while actual gradient is `31.351578776941334`. This does not demonstrate a false `converged` status, but directly matters to R02's final-gradient evidence. The public report cannot be accepted as independent final evidence.

2. **Material numerical defect: false linear convergence on finite valid graph data.** Two variables `(1,2)`, zero-target priors of weights `1e200` and `2e200`, and a zero-target difference factor of weight `1e200` give finite cost about `5e200` and finite H/g. `solve_linear(h,1e-3)` reports `converged=true`, residual `inf`, although a norm accumulated with `hypot` gives true relative equation residual `0.33333333333333331`, far above `1e-10`. `src/linear.cpp:6-9` converts the long-double squared-norm accumulation to double before taking its square root; both compared norms become infinity, and `inf <= tol*inf` succeeds. Thus the strict reference is not a universally correct certificate for all finite allowed inputs. This probe is more extreme than R02's named `1e6` scale ratio; it is not evidence that those unspecified fixtures fail. A review must nevertheless flag it before treating the reference as an oracle.

3. **Material cache boundary limitation, already acknowledged by README.** Build a cached one-variable/one-factor graph, then assign another graph with the same version count but different IDs into the same object. `StructureCache::get` records a hit and `linearize` throws `map::at`, because `src/cache.cpp:3` checks only object address and structural version. This affects ordinary replacement permitted in README, not standard versioned edit calls. It is a known unresolved boundary, not proof that R01's add/delete/weight invalidation is broken. A reference harness that reuses graph objects/caches between runs must clear caches or avoid this collision.

4. **Empty/zero derivative behavior is deterministic in these probes.** A difference factor using the same variable twice, nonzero target `2`, produces constant cost `2`, zero gradient and `converged`, leaving variable value `3`. Removing the factor gives cost `0`, `converged`, same value. This is consistent with the gradient stopping rule and illustrates why nonzero final cost alone is not failure.

5. **Benchmark/reporting gaps matter for the drafts.** `benchmarks/bench.cpp:18` exits on the first nonconverged run, so it cannot satisfy R02's “保留全部失败结果和停止原因” without a different harness. It outputs raw timings, not their median, and does not count sparse products, report final gradients/predictions/linear failure reasons, generate R01 edits, or provide R02 adverse fixtures. Its ordinary new/new[] instrumentation is appropriate for the current allocations but does not intercept every possible allocation path; extensions must obey README's explicit accounting requirement. These are qualification gaps, not failed existing tests.

Probe artifact: `/tmp/blind_review_probe.cpp` compiled against unchanged `src/*.cpp` at O3; raw serial benchmark: `/tmp/blind_review_baseline_bench.json`. The defect descriptions above include enough inputs and observations to reproduce them without those temporary files.

## 5. Review disposition

Neither draft currently supports an unqualified “difficult” label across H1/H2/H3. R01 has a substantive cross-module accepted-state correctness dependency. Its harder algorithmic claims are weakened by the permitted conservative rebuild path. R02's equality budgets admit a strict-solver approach, and its intended adaptive-design problem is not enforced by the contract.

Performance/memory qualification is **pending**, because no submission was implemented and the exact comparative workloads/boundaries are incomplete. Tool-count qualification is independently **pending**. To make a later judgment reproducible, freeze the edit generator and adverse fixtures, define evidence/error norms and failure comparisons, fix the measured boundaries/counters, and decide whether a minimum improvement or genuinely local assembly/adaptive behavior is required. Fix or explicitly delimit the baseline residual-overflow and stale-final-evidence issues before using it as a correctness oracle.
