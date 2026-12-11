Implemented separate entity-level training with real worker ownership, deduplicated associations, and atomic rejection/retry. Existing occurrence behavior is preserved.

- All 20 tests pass.
- Maximum numerical error: `3.55e-15`.
- Peak allocations: parent `1,474,322` bytes; worker `1,495,701` bytes—below `25,680,464`.

Interfaces, commands, and full results are saved in [SOLUTION.md](/work/SOLUTION.md).