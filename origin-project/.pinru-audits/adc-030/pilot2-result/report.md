# Independent pilot report

Completed the requested finite-model stationary complete-cycle diagnostic. All scientific and performance targets passed in this run. Python3.12.16 and NumPy2.0.2 only; no installs, network, other containers, host project reads, or agents. Independent reader restatement and simplest complete plan were written before implementation in plan.md.

## Findings and calculation

The old Collector.summary stderr was the binomial IID formula and ignored time dependence. The new summary labels this as iid_stderr and leaves general stderr unavailable. Sampler.cycle_frequency returns the exact stationary finite-length frequency uncertainty only for the supported fixed-kernel observation schedule. Sequential local and exchange kernels need not satisfy detailed balance; audit now tests stationarity while retaining the pairwise-flow diagnostic.

For complete cycles [0,1],[2,3],... use post-exchange cold-slot endpoints 1,3,... . The endpoint transition is K=P0@P1. The stationary center is μ=πf for f=1{cold state=0}; γ(k)=sum π h K^k h with h=f−μ. Var(mean_n)=[nγ(0)+2∑(n−k)γ(k)]/n². Iterative propagation avoids the explicit pairwise-time covariance table. All rejected states remain in time; unmatched extra step is not another observation. Raw rows are preserved.

Seed30: n=512; center=0.50525464834276468; observed frequency=0.724609375; variance=0.020606930885346521; theoretical stderr=0.14355114379671979; deviation=0.21935472665723532; z=1.5280597622256471.
Independent raw-weight/proposal-path enumeration kernel max error=5.5511151231257827e-16; independent finite-n variance=0.020606930885348838; variance absolute error=2.3175905639050143e-15 < 1e-12. Same-kernel pair-table variance=0.020606930885352457.

## Goal verification

| Goal | Result |
|---|---|
| Exact 512-cycle center, observed frequency and theoretical SE | passed; values above |
| Independent full-cycle enumeration and finite-length variance within1e-12 | passed |
| Seeds30..45 all retained, no seed selection | passed; table below and evidence.json |
| Rejects counted, no warmup/other slots/pre-exchange records, incomplete cycle ignored | passed; timestamp/count tests, collector contract, retained raw rows |
| Empty sample unavailable | passed |
| No path/RNG/frozen production changes from diagnostic | passed; same-seed twin continuation test |
| Fixed stationary applicability | passed; warmup/explicit initial/changed kernel rejected |
| Five-round complete diagnostic median no worse than pair-table reference | passed |
| Python peak no worse than pair-table reference | passed |
| Equivalent Python test and compile entrypoints, no make/dependency installation | passed; 14 tests in0.192s, compileall successful |

No scientific target remains pending. The API assumes callers do not directly overwrite replicas, step or collector samples; it is not a generic nonstationary/continuous-chain estimator. No confidence-coverage claim is inferred from the16 runs.

## Prespecified independent runs

| Seed | Frequency | Deviation | z |
|---|---|---|---|
| 30 | 0.724609375 | 0.219354726657 | 1.528059762226 |
| 31 | 0.464843750 | -0.040410898343 | -0.281508717200 |
| 32 | 0.781250000 | 0.275995351657 | 1.922627325409 |
| 33 | 0.337890625 | -0.167364023343 | -1.165884289851 |
| 34 | 0.466796875 | -0.038457773343 | -0.267902939159 |
| 35 | 0.437500000 | -0.067754648343 | -0.471989609771 |
| 36 | 0.257812500 | -0.247442148343 | -1.723721189524 |
| 37 | 0.800781250 | 0.295526601657 | 2.058685105817 |
| 38 | 0.560546875 | 0.055292226657 | 0.385174406799 |
| 39 | 0.433593750 | -0.071660898343 | -0.499201165852 |
| 40 | 0.328125000 | -0.177129648343 | -1.233913180055 |
| 41 | 0.316406250 | -0.188848398343 | -1.315547848300 |
| 42 | 0.621093750 | 0.115839101657 | 0.806953526064 |
| 43 | 0.136718750 | -0.368535898343 | -2.567279428053 |
| 44 | 0.333984375 | -0.171270273343 | -1.193095845933 |
| 45 | 0.431640625 | -0.073614023343 | -0.512806943893 |

## Performance raw results

Full sampler initialization, 1024 steps and all raw samples, identical sample validation, two-phase matrix preparation and canonical 512-point diagnostic output. Returned sampler/states/target/kernel/result alive. Direct pair table temporary; included in peak. One warmup, five raw timings, independent tracemalloc run, no interpreter baseline or JSON serialization.

The canonical diagnostic function is shared through matrix/input/output preparation; only the moment calculation differs. The separate independent full-cycle enumerator is used for correctness, while the benchmark reference first retains every pairwise time covariance and then sums. Both return the sampler holding all1024 raw records, states, stationary probabilities, full cycle matrix and diagnostic output. Both timed paths include sample validation, initialization and collection. Reference pair table is temporary and included in peak. Native NumPy allocations not necessarily represented fully by tracemalloc; this is the requested Python allocation peak, not RSS. No interpreter baseline.

optimized: raw seconds=[0.022999920998699963, 0.023135122028179467, 0.023432279005646706, 0.02509494498372078, 0.02290514699416235]; median=0.023135122028179467; Python peak=601664bytes; live returned output=221652bytes.

pair_table_reference: raw seconds=[0.029833005042746663, 0.02927719900617376, 0.029299204994458705, 0.029293871019035578, 0.02948700200067833]; median=0.029299204994458705; Python peak=2437056bytes; live returned output=225836bytes.

## Artifacts and call accounting

Code: pt/frequency.py, engine.py, collect.py, exact.py. Verification: tests/test_frequency.py, tools/frequency_check.py, tests-output.txt, check-output.txt, verification-complete. Numerical and performance evidence: evidence.json. Every seed retains1024 raw production rows in samples/seed-N.json. README documents API and applicability.

Total exec_command attempts:14. Effective calls:12, excluding calls4 and5 whose heredoc input was silently ignored because docker exec lacked -i. Those two attempts remain explicitly recorded; the earlier trace Count labels count attempts, not effective operations. Failed call6 counts as effective because it ran the original8 tests and exposed the missing-file failure. No calls were split to inflate count.

All available returned chunk IDs are recorded through call13. Full tool-call IDs are not exposed by this interface; unavailable. The final write cannot know its own returned chunk ID when composing this file; it is marked unavailable-at-write-time in trace.md. Long heredoc command bodies are summarized in trace rather than stored verbatim; exact raw-command transcript completeness is therefore pending as a logging limitation. The command metadata and results identify each attempt and retained final artifacts. No numerical or performance target is pending.
