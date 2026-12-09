# ADC-008 Capacity Register

- Topic: dynamic-shape GPU operator fusion lab.
- Domain fit: optimization is relevant to the skill, but this baseline is a JavaScript Float64 CPU reference, not a GPU kernel implementation. Performance and resource results are proxies; all task thresholds remain candidates until real accelerator evidence is available.
- Frozen baseline: React 19 + TypeScript 5.9 + Vite 7, Node 24.18, macOS arm64. Fixed GEMM/Bias/ReLU reference, three shapes, whole-graph fusion toggle, one measured sample per shape, absolute error comparison, register/scratch proxies.
- Baseline probe: typecheck/test/build pass; Playwright switches the three shape cards and fusion toggle. All five views open, but input shape editing/import, subgraph selection, resource budgets, external benchmark provenance, repeated statistics and graph versions are absent.
- Reference source: fixed deterministic Float64 output comparison and same-runtime browser execution. This does not establish GPU latency, occupancy, register counts or a hardware memory budget.

| ID | Goal | Strong simple route | Needed probes and decision | Quality criteria source | State |
| --- | --- | --- | --- | --- | --- |
| gen-01 | Evaluate new dynamic shapes | Execute reference and candidate per shape | Small, large and tail shapes; isolate shape-dependent slowdown | Frozen graph per-shape CPU baseline | Candidate; GPU target pending |
| gen-02 | Localize numerical error | Compare corresponding intermediate arrays | ReLU boundary and near-zero inputs; decide useful error summary | Float64 reference output | Candidate; P5/P6 pending |
| gen-03 | Select continuous fused subgraphs | Enumerate legal intervals | Small/large shapes and register proxy; check real fusion benefit | Existing whole graph | Candidate; P5/P6 pending |
| gen-04 | Enforce device resource budgets | Sum candidate resource estimates | Register-limited and shared-memory-limited cases | User-configured device values; threshold unvalidated | Candidate; pending |
| gen-05 | Stabilize benchmark ranking | Warm-up and repeated samples | Fixed outlier and repeat count; compare median/tail rank | Frozen single-run baseline | Candidate; pending |
| gen-06 | Recompute resources by shape | Key result by full dimensions | Same element count, different aspect ratio; compare cache-key assumptions | Three fixed shapes | Candidate; pending |
| gen-07 | Report boundary numerical behavior | Preserve per-element errors | Large, near-zero, ReLU boundary; vary tolerance | Float64 reference; threshold pending | Candidate; pending |
| gen-08 | Avoid stale result buffers | Bind outputs and reports to shape | Large-to-small switch and isolated run comparison | Same input shape output count | Candidate; pending |
| gen-09 | Bind results to graph version | Immutable graph snapshot | Modify, reload old run, compare with fresh benchmark | Existing graph and output digest | Candidate; pending |
| gen-10 | Preserve branch consumers | Track all graph outputs | One/two consumer and shape changes; verify every output | Original graph reference | Candidate; pending |
| feature-01 | Select fusion intervals | Candidate interval set | Overlap intervals and repeated nodes; check savings counted once | Existing whole-graph toggle | Candidate; pending |
| feature-02 | Edit/import arbitrary shapes | Validate per-shape inputs | Nondivisible tails, duplicate and invalid dimensions | Existing three-shape set | Candidate; pending |
| feature-03 | Configure hardware budgets | Mark feasibility per resource | Exact-limit and over-limit, separate resource classes | No device limits in baseline; threshold pending | Candidate; pending |
| feature-04 | Import external benchmark samples | Preserve source-tagged samples | Missing metadata and unit differences | Local CPU baseline plus imported source contract | Candidate; pending |
| feature-05 | Localize error by graph node | Store node-level comparisons | Multi-shape and branch output failure; compare diagnostic overhead | Final output check baseline | Candidate; pending |

All candidates need real GPU execution before GPU performance/resource acceptance. Two-round terminal probes, independent P5 review and isolated P6 runs remain pending.
