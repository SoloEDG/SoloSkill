# ADC-006 Capacity and Candidate Register

Date: 2026-12-09 (Asia/Shanghai)
Project: `/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-006`
Freeze target: the initial repository state created in this task.
Requested count: 10 code-generation tasks, 5 Feature tasks, no Bug tasks.

## Scope

The requested speculative-decoding/KV-cache simulator is outside the invoked skill's four allowed subdirections. Work proceeds under the user's explicit topic, but the skill's P5/P6 gates are not treated as passed. All 15 entries are candidates pending independent review, complete isolated solve trajectories, and platform history deduplication.

## Baseline

React 19, TypeScript 5.9, Vite 7, Node.js 24.18.0 on macOS arm64. The baseline already implements the five requested views: draft/verifier trace, paged KV cache, accept/reject ledger, and throughput/cache comparison (the trace combines draft and verifier). It handles one deterministic sequence, fixed verification pattern, a single page capacity per run, and keeps current-session history in memory.

Baseline probe: `npm run typecheck && npm test && npm run build` passed. Domain tests demonstrated a rejection with two accepted tokens, two discarded speculative tokens, a replacement token, and contiguous committed positions. Reusing free pages during a subsequent round left all page-reference/position checks passing. It has no controls or visible state for multiple sessions, prefix sharing, cancellation/resume, a hard cache budget, external verification profiles, confidence intervals, per-layer caches, parallel draft branches, stage-specific latency, or reordering/compacting page allocation. Feature gaps are noted per task below and supported by the baseline interaction plus source/API search; final interactive probe logs are still pending.

## Measured Reference

Command:

```sh
npx tsx -e 'import { benchmark } from "./src/domain.ts"; const out=[2,4,6,8].map(n=>{const s=[];for(let i=0;i<30;i++){const r=benchmark(n,200);const ms=r.reduce((a,x)=>a+x.elapsedMs,0);s.push({rate:r.reduce((a,x)=>a+x.committed,0)/ms*1000,peak:Math.max(...r.map(x=>x.cacheBytes))})}s.sort((a,b)=>a.rate-b.rate);return {draftLength:n,runs:30,rounds:200,medianTokPerSec:s[14].rate,p95TokPerSec:s[28].rate,peakBytes:Math.max(...s.map(x=>x.peak))}});console.log(JSON.stringify(out,null,2))'
```

Results (Node v24.18.0, darwin arm64; 30 runs x 200 rounds): length 2 median 89,050 tok/s, p95 111,952 tok/s, max active cache 491,520 B; length 4 median 52,676 tok/s, p95 63,061 tok/s, max 819,200 B; length 6 median 39,389 tok/s, p95 41,416 tok/s, max 819,200 B; length 8 median 39,323 tok/s, p95 40,205 tok/s, max 819,200 B. The short CPU run has visible variance; values are only simulator measurements, not GPU/model throughput or device memory. Raw command output is in `.pinru-audits/adc-006/logs/benchmark.log`.

## Candidate Capacity

| ID | Type | Independent user outcome | Baseline gap | Probe that must change implementation judgment | Quality basis | Status |
| --- | --- | --- | --- | --- | --- | --- |
| gen-01 | 0-1 | Interleave independent decode sessions | Only one sequence exists | Compare staggered completions and single-session replay | Same-work serial reference throughput and per-session position equality | Candidate; P5/P6 pending |
| gen-02 | 0-1 | Share immutable prompt-prefix cache across requests | No multi-request cache or ownership model | Reorder request completion and release a shared prefix | Page reduction against independent prefill; ref/contents invariant | Candidate; P5/P6 pending |
| gen-03 | 0-1 | Cancel/resume before verifier commit | A round runs atomically | Cancel at each draft position and compare resumed output with uninterrupted run | Resume latency vs uninterrupted baseline; exact token/page equivalence | Candidate; P5/P6 pending |
| gen-04 | 0-1 | Enforce a hard active-page budget | No memory limit or admission behavior | Force rejection near capacity and retry with a smaller budget | Active bytes never exceed configured budget; no partial commit | Candidate; P5/P6 pending |
| gen-05 | 0-1 | Load an external verifier decision profile | Verification outcomes are hard-coded | Apply valid, truncated, and inconsistent profiles | Profile application overhead vs fixed baseline; deterministic identical replay | Candidate; P5/P6 pending |
| gen-06 | 0-1 | Report confidence intervals for acceptance and throughput | Only aggregate ratio/current run exists | Vary sample count and include warmup/outlier runs | Bounded report overhead vs fixed-run baseline; repeatable seed/sample membership | Candidate; P5/P6 pending |
| gen-07 | 0-1 | Model layer-specific KV page occupancy | One page size and one aggregate byte count | Mix layer lengths and page sizes with a shared token prefix | Bytes equal summed layer allocations; throughput against uniform-page baseline | Candidate; P5/P6 pending |
| gen-08 | 0-1 | Compare multiple draft branches against one verifier | Only one draft proposal is modeled | Use branches that share prefixes and diverge at different depths | Work/throughput against serial branch runs; identical winning committed output | Candidate; P5/P6 pending |
| gen-09 | 0-1 | Attribute time to draft, verify, and cache operations | One total browser duration per round | Change one simulated stage latency while preserving others | Total equals stage sum; instrumented run cost against current measured baseline | Candidate; P5/P6 pending |
| gen-10 | 0-1 | Compact fragmented active page allocation | Pages remain in append order | Alternate rollback and growth across partial pages | Same token positions/ownership; fewer active pages than uncompacted equivalent | Candidate; P5/P6 pending |
| feature-01 | Feature | Change page capacity without discarding committed context | Changing page size resets current sequence | Repack across capacities at partially used page boundaries | Completion time against reset/replay reference; exact history and page invariants | Candidate; P5/P6 pending |
| feature-02 | Feature | Keep multiple named experiment runs comparable | Only one mutable run and its rows exist | Change settings after saving runs and compare provenance | Compare cost vs recomputing baseline runs; each result bound to its own settings | Candidate; P5/P6 pending |
| feature-03 | Feature | Inspect and select a prior round as the visible state | Only latest round is prominent | Seek across a rejection, then continue generation | Seek latency vs full replay baseline; cursor/token/cache state agree at every point | Candidate; P5/P6 pending |
| feature-04 | Feature | Export a reproducible comparison bundle | No export workflow | Export mixed accepted/rejected profiles and re-import in a clean session | Export time and size measured against in-memory baseline; exact run provenance | Candidate; P5/P6 pending |
| feature-05 | Feature | Add model latency settings to draft-length comparison | Only simulator execution time is measured | Cross draft lengths with asymmetric draft/verifier delay | Ranking and total latency consistent with configured stages; page peak unchanged from baseline | Candidate; P5/P6 pending |

## P5/P6 Preflight

The topic is outside the invoked skill's domain list, so H1/H2/H3 applicability and threshold validation require independent domain review. Prompt wording contains no source paths or implementation steps. The 15 prompts are independent candidates, not a claim of passing difficulty. No isolated solves have been run; P6 is pending for every task. Do not mark the batch accepted until platform history (including today and deprecated entries), independent P5 review, and each complete returned solve trace have been checked.
