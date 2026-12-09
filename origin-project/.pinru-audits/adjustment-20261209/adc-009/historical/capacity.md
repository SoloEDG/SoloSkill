# ADC-009 Capacity Register

- Topic: lock-free work-stealing queue failure demonstrator.
- Domain fit: outside the invoked skill's four subdirections (training consistency/migration, streaming parsers, C/C++/Rust performance, or statistics invariants). Per user instruction it is retained as a candidate project, with no claim of skill eligibility.
- Frozen baseline: React 19 + TypeScript 5.9 + Vite 7, Node 24.18, macOS arm64. Deterministic two-thread teaching fixture with one ABA trace, hazard/epoch selection, a task ledger and node retirement display. It is not a native atomic queue.
- Baseline probe: typecheck/test/build pass; Playwright switches both policies and visits five modules. Custom schedule authoring, multiple thieves, node generations, configurable protection/epochs, crash recovery and native stress/fuzz/Sanitizer workflows are absent.
- Quality source: deterministic fixture invariants only. No native throughput or memory-reclamation threshold is established; correctness requires a native implementation and concurrency stress evidence.

| ID | Goal | Strong simple route | Needed probes and decision | Quality criteria source | State |
| --- | --- | --- | --- | --- | --- |
| gen-01 | Author atomic interleavings | Replay event list | Pause around validation; compare owner/thief outcomes | Fixture task ledger | Out of scope; P5/P6 pending |
| gen-02 | Show ABA identity reuse | Track address and generation | Reuse address with changed generation; inspect stale observations | Queue node lifecycle contract | Out of scope; pending |
| gen-03 | Track hazard protection sets | Exclude protected retired nodes | One/many paused readers; measure retained nodes | Fixture retirement state | Out of scope; pending |
| gen-04 | Model stalled epochs | Delay reclamation by active epoch | Short vs long pause; observe reclaim boundary | Epoch state simulation | Out of scope; pending |
| gen-05 | Account retries and tasks | Separate failed attempts and completions | High/low conflict; compare serial ledger | Initial task set | Out of scope; pending |
| gen-06 | Attribute node references | Link thread observations to nodes | Reuse and delayed release; inspect dangling references | Fixture node status | Out of scope; pending |
| gen-07 | Add multiple thieves | Interleave owner and thief operations | Single item and narrow queue; count one winner | Initial task set | Out of scope; pending |
| gen-08 | Distinguish task instances | Assign instance identity | Reinsert same display name and replay ABA | Queue task lifecycle | Out of scope; pending |
| gen-09 | Recover thread failure | Preserve abandoned references | Fail at varied steps; compare with uninterrupted run | Fixture completion ledger | Out of scope; pending |
| gen-10 | Compare policies on same trace | Reuse immutable event input | Short/long pauses with fixed event digest | Current fixed fixture | Out of scope; pending |
| feature-01 | Edit thread schedules | Validate operation sequence | Two thieves and empty/one-item queue | Current fixed two-thread trace | Out of scope; pending |
| feature-02 | Configure reclamation parameters | Recompute from trace | Protection count and stalled duration | Existing policy toggle | Out of scope; pending |
| feature-03 | View node lifetimes | Index lifecycle by node generation | Filter repeated reuse and verify source steps | Current text trace | Out of scope; pending |
| feature-04 | Save/reload scenarios | Version serialized input | Truncated and repeated-name scenarios | Current in-memory fixture | Out of scope; pending |
| feature-05 | Report task lifecycle | Aggregate by instance ID | Detailed logging on/off and compare outputs | Current completion list | Out of scope; pending |

No candidate is suitable for the invoked skill's allowed domain without an explicit domain change. Native implementation, meaningful multi-round probes, P5 review and P6 traces are all pending.
