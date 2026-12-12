Implemented and verified.

- Exact reference agreement across both 200-edit protocols.
- Median time: **0.289 s vs 0.497 s** full rebuild.
- Extra allocation peak: **350,186 vs 786,716 bytes**.
- Original tests, convergence checks, and ASan/UBSan pass.
- C++20 native engine retained; fast-math disabled.

Interfaces, commands, and full results: [SOLUTION.md](/work/SOLUTION.md).