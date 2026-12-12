Implemented `IncrementalCache` in the native C++20 engine; the original full assembler and optimizer remain the independent reference. No solver library, objective, acceptance rule, damping rule, or stopping threshold was substituted. Native builds explicitly use `-O3 -std=c++20 -fno-fast-math`.

Use `cache.update(graph)` for the current CSR system, `columns()` for variable identities, `system().gradient` / `system().multiply(x)` for gradient/operator, and `current_cost()` for cost. `assess(graph, cache, step)` synchronizes and evaluates the complete true candidate objective without publishing parameters. Publish accepted `Trial::values` using `set_variable`, or call `optimize(graph, cache, Options{})`. Accessors describe the last synchronized point; update after edits. Counters expose evaluations/reuse/updates; `clear()` invalidates retained storage.

Globally unique mutation stamps, factor-definition revisions, and actual parameter comparisons control reuse, including graph copy/move/replacement. Only invalid residual/Jacobian rows are reevaluated. Affected gradient/matrix entries are re-summed from cached rows in the reference's double-precision ordering; this avoids subtraction drift and different near-solution decisions. Unaffected entries remain intact. Deleted contributions disappear; retained zero CSR slots contribute nothing. Unconstrained variables have zero gradient and damped step. Failed updates invalidate the cache. Accepted steps invalidate dependent rows even when sparsity is unchanged; rejection publishes nothing.

Discovery scans identities/dependencies, and affected sums may scan cached rows, especially for the shared bias. This does not claim constant-time updates or incremental factorization. Candidates always evaluate the full true objective. Concurrent mutation during a solve remains unsupported.

Run `make check`, `make sanitize`, `make demo`, `make bench`, and `make incremental-bench`. The last command runs `build/incremental --bench`. Full command outputs, all raw timing/allocation rounds, and native baseline results are preserved in [benchmarks/results.txt](benchmarks/results.txt).

Validation starts with 128 groups × 32 observations, generating 200 edits online with `std::mt19937(26)`: 50 additions, removals, weight edits, and parameter transactions each, affecting one group per transaction. The primary protocol updates at the accepted point, attempts one candidate per edit while retaining damping, then converges under the original conditions. A supplementary protocol converges after every edit. Neither precomputes solutions. Both compare every operator column, strict relative errors without a unit denominator floor, true linear residuals, candidate decisions/costs, and final parameters against full rebuilding. Edge tests cover empty rows/graphs, lost constraints, aliases, unchanged sparsity with changed definitions, 1,000 replacements, edits after rejection/acceptance, copy/move/replacement, stale assessment, and failed evaluation recovery.

Native results (GCC 12.2.0, Linux aarch64, CPU implementer 0x61):

| Result | Primary | Converge after each edit |
|---|---:|---:|
| Maximum cost / candidate-cost absolute discrepancy | 0 / 0 | 0 / 0 |
| Maximum gradient / operator relative discrepancy | 0 / 0 | 0 / 0 |
| Maximum final-parameter relative discrepancy | 0 | 0 |
| Candidate decisions | All match | All match |
| Maximum measured true linear relative residual | 9.9948117443601084e-11 | 9.8580752796055724e-11 |
| Final true cost | 1.8044404346025425e-28 | 1.3644502724675019e-24 |
| Final gradient infinity norm | 1.3180345703744934e-13 | 1.7080064296229109e-13 |
| Accepted / rejected attempts, including final solve | 154 / 48 | 259 / 28 |
| Linear iterations | 4015 | 5775 |
| Status, both engines | converged | converged |

The operator/gradient limit remains 1e-10; true-cost limit 1e-9; PCG relative tolerance 1e-10; outer gradient tolerance 1e-9 and limit 100 attempts. At synchronized points, factor edits reevaluate at most one row and local parameter edits at most 36 rows. Primary edit-point evaluations total 642,953 because accepted global parameter changes must invalidate dependent rows; the supplementary protocol totals 5,964, including initial assembly.

Each engine/protocol gets one full warm-up and five fresh sequences, alternating execution order. Timed work includes online edits, discovery, cache construction/maintenance, systems, PCG, true candidates, and convergence. Graph construction is reported separately. Allocation peaks use the frozen benchmark's extra live ordinary C++ new/new[] payload scope: all new cache/plan/work/edit/candidate storage, excluding the pre-existing graph, allocator metadata, stack, and code; not RSS. The engine uses no alternate allocation route. Benchmark assertions enforce the median-time bound and memory bound in every round.

| Round | Primary incremental s | Primary full s | Per-edit convergence incremental s | Per-edit convergence full s |
|---|---:|---:|---:|---:|
| 1 | 0.289259014 | 0.486340613 | 0.473002261 | 0.909853567 |
| 2 | 0.287124338 | 0.492335890 | 0.468571574 | 0.908812395 |
| 3 | 0.286271959 | 0.496658076 | 0.475124854 | 0.908796270 |
| 4 | 0.293385242 | 0.501110762 | 0.479400748 | 0.901431237 |
| 5 | 0.289867934 | 0.503391897 | 0.474929144 | 0.911726200 |
| **Median** | **0.289259014** | **0.496658076** | **0.474929144** | **0.908812395** |

Time ratios are **0.582411** and **0.522582**. In every round of both protocols, extra active allocation peaks are **350,186 bytes incremental versus 786,716 bytes full** (ratio 0.445124). All numerical results and iteration counts agree between engines in every measured round.

All 13 original tests and both new protocols pass. ASan/UBSan pass both original and new suites without findings; their O1 runs also agree exactly with their reference. The original demo converges (cost 3.4980200008990245e-22). Original 32/128-group benchmarks converge in all five rounds: medians 0.002455636 / 0.029607925 s, peaks 110,604 / 442,380 bytes, final costs 1.249957108599664e-20 / 9.5758957068159808e-19.

`make check` regenerates full per-edit costs, gradients, CSR operators, candidate costs/predictions/decisions, and parameter vectors in `build/edit_states.jsonl`, with a compact `build/edit_trace.csv` and final `build/final_parameters.csv`. Supplemental files have the `converged_` prefix. Each file includes the independent reference values. In the primary CSV, `gradient_inf=-1` denotes that no per-edit convergence solve was requested; the JSON contains the actual post-edit gradient vector. All 400 native JSON records were parsed and checked for exact agreement. Raw native and sanitizer output is in the preserved results file above.
