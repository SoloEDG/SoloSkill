# ADC-007 Capacity Register

- Topic: pipeline parallel bubble scheduling sandbox.
- Domain fit: distributed training execution is adjacent to the listed training/pipeline domain, but bubble scheduling itself is broader than the skill's numerical-consistency and checkpoint-migration scope. Treat every task as a candidate pending domain review.
- Frozen baseline: React 19 + TypeScript 5.9 + Vite 7, Node 24.18, macOS arm64. Four sequential stages, uniform deterministic micro-batches, a single-chain dependency, no link contention, no persisted runs.
- Baseline probe: `npm run typecheck && npm test && npm run build`; Playwright opens all five views, edits stage delay and micro-batch count, and confirms responsive layout. Exact observations: four stages and 2/4/6/8 batch controls work; delay changes stage time and dependent makespan; there is no scheduler selector, link bandwidth, per-sample workload, interruption snapshot, or user-defined partition editor.
- Reference measurements: simulator timer is browser CPU time; not GPU or network performance. Prompt criteria compare against the same frozen schedule and input. Per-candidate two-round probes and independent solve traces remain pending.

| ID | Goal | Strong simple route | Needed probes and decision | Quality criteria source | State |
| --- | --- | --- | --- | --- | --- |
| gen-01 | Attribute bubbles under stage skew | Recompute dependency schedule | Inject isolated and downstream delay; determine whether empty slots are direct or propagated | Frozen schedule makespan and event order | Candidate; P5/P6 pending |
| gen-02 | Compare schedule orders | Use two common schedules | Uniform vs skewed stage costs; compare memory residency and tail idle | Same jobs/topology under baseline | Candidate; P5/P6 pending |
| gen-03 | Model communication overlap | Treat link transfer as dependency event | Vary latency and bandwidth separately; check consumer start constraints | Existing zero-cost chain reference | Candidate; P5/P6 pending |
| gen-04 | Trace activation residency | Derive lifetimes from production/consumption | Slow consumer and fan-out; decide release boundary | Event lifetimes and reported peak | Candidate; P5/P6 pending |
| gen-05 | Explain wait propagation | Trace predecessor blockers | Perturb on/off critical path and adjacent link; compare attributed delay | Base event graph and isolated injection | Candidate; P5/P6 pending |
| gen-06 | Model shared multi-link contention | Serialize conflicted link traffic | Shared vs independent uplink, then reduced bandwidth | Fixed bytes and topology config | Candidate; P5/P6 pending |
| gen-07 | Preserve sample identities for variable work | Carry sample IDs through events | Interleave long/short jobs and compare serial reference | Same per-sample work input | Candidate; P5/P6 pending |
| gen-08 | Handle partial final micro-batch | Track real members and padding cost separately | Divisible/nondivisible batches and sample-order comparison | Input sample count and serial execution | Candidate; P5/P6 pending |
| gen-09 | Resume after preemption | Snapshot complete event state | Interrupt compute and communication; test topology change | Uninterrupted same-load run | Candidate; P5/P6 pending |
| gen-10 | Report device tail idle | Summarize unique idle intervals | Skew first/last stages; compare per-device and cluster windows | Timeline event intervals | Candidate; P5/P6 pending |
| feature-01 | Edit model partitioning | Reassign contiguous layer groups | Uniform vs hot layer; remeasure boundaries and activation edges | Existing four-stage map | Candidate; P5/P6 pending |
| feature-02 | Configure links and failures | Route through available links | Alternate path vs sole path outage; then restore | Baseline dependency graph | Candidate; P5/P6 pending |
| feature-03 | Add queue priorities | Stable priority queue with aging | Long/short mixed arrivals; check starvation and output identity | FIFO baseline trace | Candidate; P5/P6 pending |
| feature-04 | Save immutable named runs | Serialize full input and event history | Mutate settings after save; reload; compare with rerun cost | Same input/config snapshot | Candidate; P5/P6 pending |
| feature-05 | Replay stage jitter by seed | Deterministic perturbation stream | Repeat same seed and vary seed; verify dependencies stable | Existing deterministic schedule | Candidate; P5/P6 pending |

No candidate has two independent causal terminal probes, a complete isolated solve, P5 review, or P6 trajectory yet. Do not mark the batch accepted.
