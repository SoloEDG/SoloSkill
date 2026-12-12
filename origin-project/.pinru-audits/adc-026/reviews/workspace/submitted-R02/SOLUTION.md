# Solution

Implemented native C++20 PCG work scheduling; no external solver, dense matrix, or fast-math. The original linear residual target (`1e-10 * ||g||2`), gradient infinity target (`1e-9`), 100 outer attempts, default `10*n+50` linear budget, damping updates, and actual/predicted acceptance rule are unchanged.

Recursive residuals schedule certification (within 10 times the strict target, every eighth iteration, and at budget exhaustion); only a recomputed true residual certifies a linear solve. Failure exits also recompute residual evidence. PCG reuses its product buffer and caches diagonal denominators without changing arithmetic. Rejected attempts retain the current linearization; accepted objectives supply the next attempt's exact current cost. Final gradients are refreshed even at budget exhaustion. Small steps and exhausted budgets never imply convergence; failed/rejected candidates are not published.

A trial with looser early residual targets failed the hard workloads and was discarded. The final implementation reduces work while retaining strict solves; it does not claim that all ill-conditioned workloads now converge.

Interfaces: existing `solve_linear`, `assess`, and `optimize` remain. `LinearResult` exposes RHS norm, true residual and target. `Report` exposes final true cost/gradient, last predicted decrease, linear residual/target/reason, outer status, iterations and sparse product/nonzero counts. `Options::max_linear_iterations` optionally bounds linear work; zero preserves the old budget. `Options::observer/context` streams every attempt through `Evidence` without retained history; system/step pointers are valid only during the callback, which must not mutate the graph/system. `Csr::multiply_into` reuses an output buffer (aliasing rejected). CLI JSON includes these diagnostics.

Commands (run from `/work`):

```sh
make check demo sanitize
make check-coordination
./build/coordination-tests results/trials.csv
make build/coordination
./build/coordination > results/native.csv 2> results/comparison.txt
```

Measurements: GCC 12.2.0, Linux aarch64, `-O3 -std=c++20 -fno-fast-math`. Each method/workload gets one warmup and five complete solves. Fresh graphs/caches, identical initial values, objectives, stopping rules and compiler flags. Timed scope is the entire optimize call; peak tracks all added live C++ allocation payload, including analysis, sparse assembly, PCG and candidates, excluding the pre-existing graph, allocator headers, stack/code (the baseline scope). No additional allocation pathways or unmetered dense storage. Counters include failed linear solves, verification and prediction products. Independent post-solve validation is outside timing for both methods; full per-attempt audits run separately. `benchmarks/reference.cpp` preserves the baseline linear/outer algorithms, with symbol renaming and observational diagnostics only; unchanged graph/residual/assembly arithmetic is shared.

Workloads: all 32 combinations of groups 32/128, ordinary or alternating amplitudes scaled by 1e6, times [-1,1] or [.4999,.5001], and bias prior weights 1, 1e-4, 1e-8, 1e-12. Difference targets track the amplitude scales; each paired comparison uses exactly the same graph. No failed workload is excluded.

Results: all 32 performance/resource/objective comparisons pass. Eight workloads converge in both methods; 24 in both return `iteration_limit`. Independent long-double gradients certify every convergence. All final objectives match the reference exactly (maximum difference 0, limit 1e-8). Trial audit: 2,490 attempts, 1,747 accepted steps, 117 linear failures, zero invalid acceptances; true linear residual and prediction independently checked. Zero-budget, one-linear-iteration failure, invalid-option and tiny-step termination cases pass. The original 13 checks pass, including ASan/UBSan; the original demo and benchmark also pass.

Median time ratios scheduled/strict range 0.4231–0.9259; sparse product ratios 0.5667–0.8992. Maximum independently computed gradient among converged workloads: 4.45883928e-11. Peak added state equals the reference on every repeat: 110,604 bytes (32 groups), 442,380 bytes (128 groups).

Full workload summary below: S=scaled amplitudes, N=narrow times; C=converged, L=iteration_limit. Times and products are strict → scheduled; cost and independent gradient describe the returned scheduled parameters (including failures).

|Groups|S|N|Prior|Status|Median ms|Sparse products|Final cost|Independent gradient|
|---:|---:|---:|---:|:---:|---:|---:|---:|---:|
|32|0|0|1|C|2.557 → 2.104|83 → 53|1.24996e-20|4.39419e-11|
|32|0|0|0.0001|C|5.796 → 3.744|204 → 132|1.108e-19|2.9146e-11|
|32|0|0|1e-08|C|5.798 → 3.752|204 → 132|1.10993e-19|2.91681e-11|
|32|0|0|1e-12|C|5.800 → 3.718|204 → 132|1.10992e-19|2.91646e-11|
|32|0|1|1|L|67.420 → 55.499|11084 → 6887|8.45824e-08|0.00145893|
|32|0|1|0.0001|L|73.630 → 62.225|14252 → 8613|1.48173e-07|0.00236395|
|32|0|1|1e-08|L|77.687 → 63.201|14860 → 8748|3.55289e-09|0.000102636|
|32|0|1|1e-12|L|78.799 → 65.367|15040 → 8844|7.32419e-10|0.000446529|
|32|1|0|1|L|45.201 → 19.125|1408 → 933|4.50055e-18|0.00681779|
|32|1|0|0.0001|L|53.764 → 39.722|7695 → 6919|0.000778758|0.00625395|
|32|1|0|1e-08|L|54.325 → 39.524|7650 → 6828|1.04139e-05|0.00170915|
|32|1|0|1e-12|L|54.045 → 40.113|7662 → 6843|7.89677e-06|0.0128791|
|32|1|1|1|L|65.701 → 50.034|9500 → 5475|12603.5|2.17145e+07|
|32|1|1|0.0001|L|84.409 → 66.743|16586 → 9579|83034.2|5.23586e+07|
|32|1|1|1e-08|L|85.000 → 68.230|16644 → 9604|132239|207644|
|32|1|1|1e-12|L|84.508 → 68.982|16652 → 9610|132238|207715|
|128|0|0|1|C|29.832 → 18.491|215 → 143|9.5759e-19|4.45884e-11|
|128|0|0|0.0001|C|28.189 → 18.119|188 → 119|4.71004e-19|3.06033e-11|
|128|0|0|1e-08|C|28.424 → 18.088|188 → 119|4.71221e-19|3.06086e-11|
|128|0|0|1e-12|C|28.358 → 18.088|188 → 119|4.71221e-19|3.06108e-11|
|128|0|1|1|L|462.920 → 412.370|29360 → 18174|3.38537e-07|0.00583954|
|128|0|1|0.0001|L|570.518 → 526.188|40464 → 24066|4.67828e-07|0.00898866|
|128|0|1|1e-08|L|659.885 → 610.984|52082 → 31021|3.93566e-09|0.00220554|
|128|0|1|1e-12|L|662.428 → 611.444|52304 → 31156|3.61904e-09|0.00215873|
|128|1|0|1|L|225.022 → 139.815|5063 → 4403|0.000684168|0.0084509|
|128|1|0|0.0001|L|218.567 → 135.174|4635 → 4004|0.0619524|0.0129514|
|128|1|0|1e-08|L|220.522 → 133.015|4414 → 3770|0.0222963|0.00772679|
|128|1|0|1e-12|L|218.532 → 135.545|4410 → 3766|0.0224004|0.0079204|
|128|1|1|1|L|543.193 → 466.613|37078 → 21015|40061.3|2.41479e+07|
|128|1|1|0.0001|L|563.955 → 492.379|37544 → 21285|40060.4|2.4148e+07|
|128|1|1|1e-08|L|565.047 → 491.277|37548 → 21285|40060.4|2.4148e+07|
|128|1|1|1e-12|L|600.235 → 490.089|37520 → 21264|40060.4|2.4148e+07|

Full precision, all 320 timed results (including failures), stop reasons, objectives, gradients, predictions, true residuals/targets, linear iterations, nonzero work and peaks: [results/native.csv](results/native.csv). Per-workload executable threshold verdicts: [results/comparison.txt](results/comparison.txt). Every audited attempt, including linear failure reasons: [results/trials.csv](results/trials.csv); summary: [results/verification.txt](results/verification.txt). Build/normal/sanitizer results: [results/checks.log](results/checks.log). Exploratory failed variants are retained in `results/experiments/`; their overlapping runs are not used for the final performance claims.
