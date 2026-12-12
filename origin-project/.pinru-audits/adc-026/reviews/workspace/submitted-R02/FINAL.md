Implemented and verified. Results and commands: [SOLUTION.md](/work/SOLUTION.md).

- All 32 workload comparisons passed.
- Median solves were 7.4–57.7% faster; sparse products decreased 10.1–43.3%.
- Peak added memory unchanged; final objectives matched the strict reference exactly.
- Eight workloads converged; 24 explicitly returned `iteration_limit`.
- No invalid accepted steps. Normal tests, benchmarks, and ASan/UBSan passed.