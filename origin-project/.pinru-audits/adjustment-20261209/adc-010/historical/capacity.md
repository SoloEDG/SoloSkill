# ADC-010 Capacity Register

- Topic: MoE expert routing congestion diagnostics.
- Domain fit: distributed training/batch routing with sample identity and measured workload is adjacent to the skill's pipeline/numerical-correctness domain. General route scheduling and network congestion still need independent scope review.
- Frozen baseline: React 19 + TypeScript 5.9 + Vite 7, Node 24.18, macOS arm64. Fixed six-token batch, four experts, two devices, top-1 highest-score route, uniform capacity, overflow records, static cross-device byte accounting.
- Baseline probe: typecheck/test/build pass; Playwright visits all five modules, edits expert capacity and toggles the candidate-order view. Top-k, per-expert capacity, editable mapping, link queue timing, workload weighting, batch history and route optimization are absent.
- Reference source: fixed six-token input identities and route report. Network delay is not measured; throughput and capacity targets need repeated baseline measurements before they can be accepted.

| ID | Goal | Strong simple route | Needed probes and decision | Quality criteria source | State |
| --- | --- | --- | --- | --- | --- |
| gen-01 | Add top-k and overflow policy | Candidate fallback subject to capacity | Hot-expert and tied scores; verify one final state per token | Six-token route baseline and identity ledger | Candidate; P5/P6 pending |
| gen-02 | Per-expert capacities | Capacity table by expert and device | Uniform vs skewed memory; measure throughput and overflow | Current uniform capacity | Candidate; pending |
| gen-03 | Model device link queues | Serialize by link availability | Co-located vs spread hot experts; check bytes and queue wait | Static byte counter baseline | Candidate; pending |
| gen-04 | Deterministic tie decisions | Stable score tie rule | Shuffle inputs and tie scores; compare route digests | Existing fixed order | Candidate; pending |
| gen-05 | Attribute overflow by sample | Preserve sample/token IDs through routing | Multiple tokens per sample and single hot expert | Current route list | Candidate; pending |
| gen-06 | Work-weighted load | Sum cost as well as token count | Few heavy vs many light tokens; compare queue tail | Current count-only loads | Candidate; pending |
| gen-07 | Scan capacity and memory | Sweep fixed samples across capacities | Capacity/route balance tradeoff; exclude device-limit violations | Input batch and device capacity config | Candidate; pending |
| gen-08 | Support out-of-order messages | Reorder completion with identity map | Reverse arrival and equal delay; verify token restoration | Current in-order route display | Candidate; pending |
| gen-09 | Save route comparison runs | Immutable run config and input digest | Change topology after save; reload and compare route | Current single run | Candidate; pending |
| gen-10 | Explain sample-level hot spots | Link sample→token→expert→device | Hot and balanced batches; aggregate/detail conservation | Current expert totals | Candidate; pending |
| feature-01 | Add true load-aware route policy | Select feasible candidate by current load | Hot and uniform score distributions; compare overflow and traffic | Current top-1 route and candidate reorder toggle | Candidate; pending |
| feature-02 | Configure per-expert capacity | Re-evaluate affected routes | Low-memory device and skewed capacities | Existing global capacity | Candidate; pending |
| feature-03 | Edit device links/mapping | Recompute paths and transfer windows | Co-located and separated experts under bottleneck | Fixed device mapping | Candidate; pending |
| feature-04 | Compare multi-candidate routing | Shared batch candidate evaluation | Single and multiple choices under capacity pressure | Existing top-1 baseline | Candidate; pending |
| feature-05 | Preserve named batch history | Freeze samples and route settings | Mix batches and reload old route | Existing ephemeral report | Candidate; pending |

Candidate thresholds need batch-scale repeated measurements and independent review. No task has two complete causal probe rounds or a P6 solve trace.
