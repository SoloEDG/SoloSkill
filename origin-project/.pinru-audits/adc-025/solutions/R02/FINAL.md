Implemented shared subtree storage, rereadable handles, independent reader leases, and query cancellation while preserving XML/query semantics.

- All 24 tests pass.
- Retained XML peak: **262,381 bytes**, below **524,624-byte** limit.
- Traced peak: **362,445 bytes**, versus **1,063,935 bytes** for the tree reference.
- All 96 results matched across five measured runs.

Interfaces, commands, and full results: [SOLUTION.md](/work/SOLUTION.md).