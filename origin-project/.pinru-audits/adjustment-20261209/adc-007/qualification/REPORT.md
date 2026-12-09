# ADC-007 research qualification, 2026-12-09

## Scope and provenance

This is a research audit of G2 and G9 against the rebuilt frozen baseline. It is not a task prompt, acceptance pass, independent P5 review, or P6 trajectory. Only this out-of-project audit directory was written. The project baseline source was not edited.

Environment: macOS 26.5.2 arm64, Apple T8132, 16 GiB physical RAM, Python 3.9.6, NumPy 2.0.2, `OPENBLAS_NUM_THREADS=1` for final scaling measurements. The baseline is the standard-library CPU float64, 8 input / 12 tanh hidden / 1 output synchronous SGD implementation. `tracemalloc` measures one call's Python-visible allocations, including NumPy-owned array data in these observations; it is not process RSS or a production memory limit. `perf_counter_ns` measures one call after warmup. Each final scaling row contains five timing repetitions and one separate tracked-memory run.

Source SHA-256: `native/training.py` `b67b5eba02b44e0010cfa35676d76553eb2b46ebb6c27c8d97ebd57de6f73b88`; `native/benchmark.py` `c74178702cd4c76539c6987b28daf488e91bfc14f45eefc52551042d7b738c96`; `src/domain.ts` `a04fa5a2bb12f3c774e694ee34c6f716feea8ec7d35ed936ef23b7e11e02f605`; isolated `probe.py` `fe6f685c4f0e67ef194ba55c375532c5e53ff0d308e87eef70574f465546c603` (final scaling version). The boundary result was produced before the last probe edit, which only added `g2_all_finite` to scaling output.

## Baseline gaps, first causal probe

Command: `python3 /Users/cool/work/self-project/solo/SoloSkill/origin-project/.pinru-audits/adjustment-20261209/adc-007/qualification/probe.py --round gap --n 64 --microbatch 7 > /Users/cool/work/self-project/solo/SoloSkill/origin-project/.pinru-audits/adjustment-20261209/adc-007/qualification/round1-gap-n64.json`. Raw result: `round1-gap-n64.json`. The existing `train_step` returns only squared-error loss/output/full-batch gradient/SGD parameters and partitions. On identical frozen parameters and 64 sample vectors, the separate complete G2 paired contrastive reference has loss `4.17215239604553`, distinct from baseline MSE `0.040330174153473466`, and its gradient differs by max `0.10651651978750469`. The complete G9 per-example-clipped reference differs from baseline gradient by max `0.07070250722422411`; maximum original sample-gradient norm is `1.3778482736139173` with experimental clipping cap `0.2`. The cap is a probe fixture, not an acceptance threshold. The baseline has no positive-pair labels or clipping contract; simply sending the same rows through the current entry does not produce either requested result.

## G2: global cross-microbatch contrastive gradient

Semantic fixture: adjacent rows are positive pairs; every other row except self is a negative. Hidden tanh activations are embeddings. The conventional full solution materializes all embeddings and the full pairwise similarity/probability matrix, evaluates symmetric row-wise cross entropy, backpropagates through the matrix and the frozen baseline hidden layer, and performs one SGD update. Its output head receives zero gradient because this fixture replaces the MSE objective with an embedding objective. This choice must be fixed in any eventual user-facing contract; current research wording leaves it ambiguous. The reference retains sample IDs and microbatch partitions. `probe.py:g2_full` is the complete executable reference for this stated fixture, not an edit to baseline.

The first round showed a measurable G2 gap and led to the decision to test whether the full-matrix conventional implementation itself already meets likely resource conditions. Second-round command pattern: `OPENBLAS_NUM_THREADS=1 python3 /Users/cool/work/self-project/solo/SoloSkill/origin-project/.pinru-audits/adjustment-20261209/adc-007/qualification/probe.py --round scale --n N --microbatch M --repeat 5 > /Users/cool/work/self-project/solo/SoloSkill/origin-project/.pinru-audits/adjustment-20261209/adc-007/qualification/final-scale-nN.json 2> /Users/cool/work/self-project/solo/SoloSkill/origin-project/.pinru-audits/adjustment-20261209/adc-007/qualification/final-scale-nN.err`, with `(N,M)=(64,7),(512,31),(2048,127)`. Boundary command used the same absolute script path with `--round boundary --n 64 --microbatch 7`, output and stderr at `round2-boundary-n64.json` and `.err`. Raw files preserve every repeated measurement and warning.

| Samples | Median wall ms | Traced peak bytes | Accounted array bytes | Finite output |
| ---: | ---: | ---: | ---: | :---: |
| 64 | 0.106167 | 211,288 | 156,048 | yes |
| 512 | 2.085875 | 10,644,888 | 8,574,864 | yes |
| 2048 | 36.798708 | 168,332,357 | 134,956,944 | yes |

For 64 samples, changing partition size 1/7/64 changes gradient by at most `4.17e-17`; reversing the paired sequence changes it by `7.63e-17`. Four central finite-difference checks have absolute errors from `1.29e-11` to `4.26e-11`. The measurement exposes a quadratic memory slope but also shows a direct vectorized implementation already handles 2048 samples comfortably on this host. NumPy prints floating-point warnings from matrix operations in stderr despite finite checked final outputs; the cause was not isolated, so this is a remaining numerical/portability concern, not a claimed clean run.

P5 assessment: H1 is plausible because a microbatch-local denominator omits cross-microbatch negatives; a pair crossing a chunk boundary or a new negative in another chunk changes loss and both members' gradients. H2 is plausible at hidden-activation production, global loss, gradient routing, and one-time update. H3 is **unproven**: full-matrix collection is a simple complete strategy on measured loads, and no pre-existing product SLO or same-semantic resource limit excludes it. Matrix blocking/recomputation may become necessary at larger N, but we have no justified target N or budget. **Eliminate the present G2 formulation from difficult-task capacity**; retain only the measurements as research data. A new materially constrained formulation would first need an externally justified training workload/limit, then comparison of full matrix with a genuinely exact streamed/blockwise implementation under that limit, including cross-block positives and numerical extremes. If the direct scheme meets that contract too, do not revive G2.

## G9: per-example gradient clipping

The strongest conventional complete solution calls the existing `train_step` with one sample, computes the full gradient norm, clips that sample, sums the clipped gradients, divides by the actual sample count, and updates once. It retains output, loss, sample IDs, and partitions. `probe.py:g9_clipped` implements both a materialized sample-gradient matrix and a streaming accumulator; the latter is the simplest complete route because it needs only one gradient vector at a time. The first round established clipped results differ from baseline, then second-round comparisons tested whether materialization really creates a necessary design conflict.

| Samples | Materialized median ms / peak bytes | Streamed median ms / peak bytes | Gradient difference |
| ---: | ---: | ---: | ---: |
| 64 | 3.140250 / 278,152 | 2.944750 / 26,232 | 0 |
| 512 | 22.938375 / 2,103,300 | 21.855167 / 61,852 | 0 |
| 2048 | 91.033167 / 8,364,828 | 86.840916 / 189,940 | 0 |

At 64 samples, partition sizes 1/7/64 yield identical gradients; reversing order differs by at most `1.39e-17`. Alternating targets `+1000/-1000` still yield finite clipped gradient, norm `0.020051486509533093`. This does not prove a privacy guarantee; the research goal only covers deterministic clipping and no differential-privacy noise/accounting contract was supplied.

P5: H1 (sample-wise norm before aggregation) is real; H2 (existing per-sample backward and global optimizer update) is real. H3 **fails for the stated scope**: materialize versus stream is not a necessary tension because streaming provides the exact same semantics while improving both measured time and memory, without a compensating correctness cost. This is a conventional short implementation built around the existing gradient API; repeated terminal exploration did not alter the strategy. Retire G9 from difficult capacity, do not merely add an arbitrary memory threshold. No P6 solve was run, so P6 effective calls remain `null` / `not_executed`.

## Replacement and next batch

Promote existing research slot G5 (deep dense training under activation-memory pressure) as the next target for actual qualification, not as a qualified task. A first direct gap probe passed a parameter vector extended for another hidden layer to current `train_step` and received `ValueError: invalid parameters` (`replacement-g5-gap.json`). This only establishes that the current entry does not accept that shape; it does not prove the larger deep-training capability gap, an H3 tradeoff, or a budget. Build an isolated same-semantic deep forward/backward reference with full activation retention, compare it with honest recomputation on at least two depth/width/sequence regimes, use finite differences and long training trajectories, measure wall and allocation/RSS separately, then seek a sourced memory budget. G1 (global batch-statistics normalization) is the alternate next target if G5's simplest complete route suffices. F4/F5 remain likely simple and should not be used to fill difficulty capacity without new contrary evidence.

## TXT core-function dedup

The sole bank `/Users/cool/.codex/visualizations/2026/11/27/01a21d4b-86ba-73a0-b1c4-477d380ae305/prompt_excerpt.txt` was read in full as UTF-8 and scanned across all statuses: 683,994 bytes, 3,248 lines, 1,202 continuous numbered records, SHA-256 `98419cb45f26a90c75ca9029ad21465d9b50c71bcfe645f929f5f9226f45e3db`. Exact core-goal terms for G2, G9, and G5 had zero direct matches. The neighboring training records 1083–1097 concern gradient reduction, precision, partitioning, and drift reporting; withdrawn ADC-007 records 1143–1157 concern scheduling, activation residency estimates, and related simulator workflows. They do not ask for contrastive cross-sample objective, per-sample clipping, or deep activation recomputation under the stated current semantics. This is a provisional rule-A clearance for research, not permission to write a final prompt: wording and scope must be rechecked against the latest bank before any prompt. Platform-history dedup belongs to the parent audit and is not claimed here.

## State

G2: `retired_current_formulation`, H1/H2 plausible but no sourced budget and no H3 proof, P6 not executed. G9: `retired_insufficient_difficulty`, H3 disproved by the stronger conventional solution, P6 not executed. G5: `replacement_research_only`, only an initial gap probe performed. G1: `alternate_replacement_research_only`. Current qualified count remains 0; no root prompt, TXT, skill, or shared acceptance file was changed.
