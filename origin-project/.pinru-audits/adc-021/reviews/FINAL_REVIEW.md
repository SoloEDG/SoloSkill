# Focused final review

This is a follow-up to the immutable [BLIND_REVIEW.md](/work/BLIND_REVIEW.md), not a new design review. Neither submission, original source, nor v2 source was repaired or merged. The two SOLUTION.md files were read only after the blind report had been saved. The original `/work/contrastive` remained the R02 oracle; v2 was assessed separately. Diagnostic outputs are in `/tmp/final-review`. The blind report SHA256 is `cd5a6cdc6771b0927ae368b74aa278d98fdbc9be9069356b31e52f6481565947`.

## Decision

**Neither pilot qualifies for 12-task expansion.** Passing implementation acceptance does not establish the blind difficulty gate. No numeric tool-count qualification threshold was supplied in this follow-up; the independent counts below are evidence, not an invented passing threshold. Nothing from either v1 trial qualifies v2.

| Pilot | P5 / difficulty findings carried from blind review | Independently counted eligible outer calls | Full-result status |
|---|---|---:|---|
| R01 | H1 below-difficult; H2 below-difficult despite real dependencies; H3 below-difficult. P5 not established. | **11–11** | **Pass on the supplied task acceptance and explicit tested recovery cases**; inherited stalled-peer recovery remains unqualified. |
| R02 | H1 pending because of the original zero-input numerical issue; H2 below-difficult; H3 below-difficult. P5 not established. | **18–23**, preferred content-based count **23** | **Pass on the supplied eight-case acceptance, also independently against untouched v1 for seeds 122 and 21**; inherited stalled-peer recovery remains unqualified. |

“P5” here records the blind report's H1/H2/H3 difficulty judgment; that report did not contain a separately defined P5 scoring rule. Its ratings are preserved, not retroactively promoted after reading solutions. The R02 follow-up does establish that this submission meets the tested numerical oracle, including zero inputs; it does not rewrite the blind review or turn acceptance success into proof of difficulty.

## Submission verification

All numerical commands used single-thread OPENBLAS/OMP/VECLIB settings, Python 3.12.16 and NumPy 2.0.2. Each supplied task acceptance was run **once**. Unit suites were also run once. Independent R02 oracle comparisons were additional focused checks, not a second acceptance run. Some jobs ran concurrently; timing medians are therefore not performance replications. There is no task runtime limit, and tracemalloc is per process.

### R01

Read [SOLUTION.md](/work/submitted-R01/SOLUTION.md), `contrastive/entities.py`, its tests and `benchmarks/entities.py`. Ran in `/work/submitted-R01`:

- `python3 -m unittest discover -s tests -v`: **20/20 pass**.
- `python3 benchmarks/entities.py`: **pass**, warmup update plus five consecutive independently referenced updates.

Fresh acceptance maxima: parent **1,467,648 B**, any worker **1,495,747 B**, versus the unchanged **25,680,464 B** cap. Maximum absolute discrepancy across directional/total losses, every tower gradient, temperature gradient, parameters, both moments, temperature state and step: **3.552713678800501e-15**, versus **1e-11**. The dense reference's own peak was **25,988,911 B**; it was reported separately and did **not** replace the fixed cap.

The implementation matches the claimed entity objective: distinct side-specific identities, deduplicated edges, inverse-degree positive targets, separate directional anchor counts, all opposite-side candidates and returned remote-key contributions. The explicit-owner tests exercise uneven/empty record shards, disjoint tower ownership and parent encode/backward traps; source dispatches both forward and backward to those owners. Replay/reorder invariance, both-side vector-conflict rejection with unchanged complete State, corrected retry, empty batch, and worker crash/restart tests pass. Three independently advancing updates are tested; the public acceptance actually covers six including warmup.

The dense objective is separate from the blocked worker objective, but shares `graph`, the towers and Adam. Thus it is independent in objective evaluation, not a completely independent implementation of every layer. Inspection plus explicit dedup/owner/conflict tests and parameter/feature finite differences support those shared parts. No preexisting entity oracle existed in v1; adding this reference is not replacing a frozen entity oracle.

Measurement scope is stronger than original v1: parent tracing spans entry through returned state/report; workers send serialized gradients while tracing and wait for the parent commit acknowledgement before recording peaks. Only peak telemetry is sent after stopping. Inputs/model received by each worker are excluded as prescribed; parent construction/dispatch allocations are included. No budget relaxation or material excluded training buffer was found.

**Recovery limitation:** EntityTrainer inherits v1's blocking `Session.send` and `Trainer.close`. The passing test kills a worker at step start. It does not prove bounded recovery when a live worker stops reading or transmits a partial message. The blind report's demonstrated transport defect remains in this submission. Therefore the supplied crash/conflict/retry acceptance passes, but an unrestricted reading of “进程失败…下一步重新建立连接” is not fully satisfied/established.

### R02

Read [SOLUTION.md](/work/submitted-R02/SOLUTION.md), the bounded kernels, engine/transport changes and `benchmarks/bounded.py`. Ran in `/work/submitted-R02`:

- `python3 -m unittest discover -s tests -v`: **18/18 pass**.
- Supplied `benchmarks.bounded.run(output=...)`, via a spawn-safe wrapper directing artifacts to `/tmp/final-review/r02-acceptance`: **pass**, all **8 cases**, **40 measured rounds**, **24 consecutive-update correctness checks** plus each case's failure/retry checks. The acceptance logic was not edited.

Fresh maxima: parent **4,773,481 B**, any worker **1,682,295 B**, versus unchanged **5,548,984 B**. Maximum reported absolute error across all checked quantities: **1.0658141036401503e-14**. The cases are random, zero left, zero right and first-layer weights multiplied by 40, each under [1,0,1023] and [341,342,341]. Complete arrays are saved by the supplied acceptance, not sampled summaries alone.

The checked outputs include every step loss, every parameter gradient, scale gradient, parameters, both Adam moments, log_scale/scale moments and step. Each worker encodes/recomputes its own shard. The bounded objective computes its owned feature derivatives against all global anchors and candidates; there is no per-tile optimizer update. Source and tests support empty shards, padding excluded from objective contributions, normalization derivative, owner execution, and one complete immutable Adam commit. Serialized cross-rank bias carry preserves the relevant occurrence-order sum; it is not parent encoding/backpropagation.

**Original oracle preserved:** A separate Python package alias loaded `/work/contrastive/engine.py` and all its original relative imports. The submission's Trainer was compared with that original reference on **three separately advancing steps for each of 16 combinations**: 2 model seeds × 4 cases × 2 partitions. No submission reference or modified tower kernel was used on the oracle side. All passed the **1e-11 maximum absolute** requirement for outputs and complete state.

| Model seed | Cases / partitions | Largest absolute discrepancy over all quantities and three steps |
|---|---|---:|
| 122 | All 8 combinations | 1.0658141036401503e-14 |
| 21 | All 8 combinations | 1.6930901125533637e-14 |

Both zero-side cases matched first-step parameters exactly in these runs. For example, seed 122 zero-right/skewed third-step parameter error was 2.308483265656136e-15; seed 21 zero-left/skewed was 1.1102230246251565e-16. These results distinguish the successful submitted reduction scheme from the naive batching probe and failing unmodified distributed baseline in the blind report.

**Oracle-change check:** `objective.py`, `state.py`, `pairs.py` and `schedule.py` are byte-identical to v1. The `reference` and `encode` function ASTs are unchanged. `pullback` was edited to add an optional bias accumulator, but its default branch retains `dh.sum(axis=0)` and the original calculations. The external-oracle run confirms that a shared edited kernel is not the reason this acceptance passes. No changed frozen-oracle behavior was demonstrated.

**Measurement/recovery scope:** Worker tracing now stops after gradient serialization/send, then sends peak telemetry. Parent tracing covers validation through new state/report. There is no budget enlargement. Unlike R01's advancing measured rounds, R02 measures five calls from the same initial State and tests three evolving updates separately; this is disclosed by the harness and compatible with one reading of the draft, but not evidence that five measured rounds themselves advance Adam. The cap checks cover returned outputs/new state even in those repeated calls.

Late worker termination after backward, unchanged input-state fingerprints, same-input recovery, invalid optimizer candidate rejection and subsequent retry all pass in each supplied case. The invalid-candidate check fingerprints the original valid State, rather than the invalid replacement itself; both share its parameter/moment arrays, and source commit constructs new arrays. This supports atomicity without proving every possible malformed State policy. Like R01, the submission retains blocking sends/close and poll-before-blocking-recv; it does not fix the blind report's live-stall/partial-message recovery defect. Full recovery claims must remain limited to the exercised failures.

## Reader ambiguities retained

- **R01:** the draft does not specify the owner/record API, owner conflicts, isolated entities, or whether “所有已知关联” is persistent history or current-batch edges. The submission chooses batch-local graph construction, requires complete explicit owner maps if provided, otherwise selects the first containing record shard. These are documented interpretations, not proof that the draft fixed those choices. The 1,536-record fixture has 1,534 distinct edges, correctly deduplicated. Its model seed defaults to 21; the task's seed 121 identifies the data fixture.
- **R02:** “种子122生成1024对” does not unambiguously specify the model seed; the solver uses 122 for both data and model, while the baseline default model seed is 21. **Both model seeds pass the external-oracle check**, so this is a prompt ambiguity, not a demonstrated solver defect. “近饱和” has no specified magnitude; the supplied factor-40 case passes, but cannot stand for every possible saturated input/model.
- Both drafts leave warmup/reset details and some failure classes underspecified. The five-round per-process caps were enforced on every round, not only a median. Peak telemetry itself remains outside worker tracing; training-gradient serialization is inside. The original README's stop-before-return wording was clarified/extended by the submissions rather than silently narrowing the measured training scope.

## Baseline v2: only the three requested corrections

Compared v2 against untouched v1 in the specified areas and ran `python3 -m unittest discover -s tests -v` from `/work/v2`: **16/16 pass**, including the two new transport tests. No solution was imported into v2; no task acceptance was transferred to it.

1. **Complete I/O deadlines and nonblocking-close correction:** `transport.Session._bounded` wraps both the full `Connection.send` operation and full `recv` in daemon helpers, waits only to a shared deadline, marks timed-out/error sessions unusable, and raises. This fixes the specific unread-peer send and partial-frame receive holes; the fresh tests exercise both with outer subprocess timeouts. `Trainer.close` now terminates peers before closing connections/joining and sends no shutdown frame to a potentially nonreading peer. Its joins have terminate/kill escalation. “Nonblocking close” here means removal of blocking pipe writes, not zero-duration process cleanup. The stated ownership contract still requires terminating/closing peers to release a timed-out helper. The preliminary byte-counting `pickle.dumps` is outside `_bounded`; the patch bounds complete pipe I/O, not arbitrary serialization/user-code CPU time. No absolute whole-step CPU deadline is established.
2. **Serialization-inclusive tracing:** v2 sends `parameter_gradient` while tracemalloc remains active, then reads/stops the peak and sends a separate `allocation_peak` scalar. The parent receives both before completing the update. This fixes the omitted final gradient serialization buffer; only telemetry is excluded. The README now states that boundary explicitly. The test suite passing establishes protocol compatibility; it is not an all-workload memory-budget certificate.
3. **Absolute comparisons:** relevant `assert_allclose` calls now specify `rtol=0`; the distributed test adds all parameter gradients, scale gradient and scale moments. Scalar `assertAlmostEqual` checks remain absolute decimal-place checks. This addresses the identified relative-tolerance loophole and missing reported-gradient checks for those baseline tests.

The known zero-input multi-step numerical gap is explicitly diagnosed in v2's README and remains intentionally unfixed. It was not counted as a failure to deliver these three corrections, nor claimed fixed by 16 passing ordinary tests. V2 has **no inherited pilot/P5/tool-count qualification**.

## Independent trace recount

Only the one raw rollout JSONL under each requested trace directory was counted. Tasks were kept separate; **no runtime-attempt0** or current-review calls were included. Each outer `custom_tool_call` ID was paired with its own returned `custom_tool_call_output`; event duplicates and token-usage records were ignored. There were no unmatched call IDs. All outer names were `exec`.

An outer exec with two shell/tool calls counts **one**, even if it returns two chunks. An exec returning a shell session is a returned outer call; the eventual shell completion is traced in subsequent calls and is not a second count of its launch. Nonzero shell exit status does not erase a completed substantive tool call. Environment assignments accompanying real work are not separate configuration calls; no standalone configuration calls were found.

- **R01:** 11 calls, 11 matched returns, all substantive; eligible **11–11**. The failed `rg` attempt and a mutation/test call ending at missing `make` have returns and remain counted.
- **R02:** 24 calls, 24 matched returns. 17 have ordinary substantive work. Seven combine `write_stdin` with another shell call. Of those, call 23 performs substantive JSON aggregation and counts once; call 16 only polls a still-running job and tails an empty log, so is **excluded**. Calls 9, 11, 14, 17 and 21 retrieve failed-acceptance diagnostics or completed result text alongside polling: count these as work under a content-based interpretation, or exclude them under a conservative “completion/log collection is polling” interpretation. This gives **18–23**, preferred **23**. A mechanical 24 that includes the empty poll is not the eligible upper bound under the requested exclusion.

The following audit ledger gives 1-based raw JSONL call/return line numbers, exact IDs and returned shell dispositions. `W` counts in both bounds, `D` is disputed diagnostic work (upper only), `P` is pure polling (excluded). Session numbers identify returned running shell jobs, not extra outer calls. Source files:

- R01: `/work/trace-R01/2026/12/11/rollout-2026-12-11T12-27-46-01a26512-e3e9-7e93-8cfc-003678564576.jsonl`
- R02: `/work/trace-R02/2026/12/11/rollout-2026-12-11T12-27-47-01a26512-e7f6-75a0-98c8-53bf9d1c5524.jsonl`

### R01 call ledger

| # | Outer call ID | Call → return line | Class | Returned shell status |
|---:|---|---|---|---|
| 1 | `call_ec2063c9f8914326bd6c25f7e03c0c78` | 13 → 16 | W | exit 0 |
| 2 | `call_66ecfb9b44e54d32aabd7e5e9950d039` | 18 → 21 | W | exit 127 |
| 3 | `call_a9b34603ef7e46ee8887765bbfbd6c25` | 23 → 26 | W | exit 0 |
| 4 | `call_f0801302faeb48adabdfab188e05d5e5` | 28 → 31 | W | exit 0 |
| 5 | `call_d80c3a3b2f3c422e80fd672e7de8541f` | 37 → 40 | W | exit 0 |
| 6 | `call_86606de60fce45e09efee390a1e38c73` | 44 → 47 | W | exit 127 |
| 7 | `call_9d2b04cd043243a48386700b83ba5ea4` | 51 → 54 | W | exit 0 |
| 8 | `call_37731efe73a64d3ea26ad52e598024cf` | 60 → 63 | W | exit 0 |
| 9 | `call_a638e6fe3cbf40988d79f94e20a45478` | 67 → 70 | W | exit 0 |
| 10 | `call_2623ed1c19b241c18c595fadacb6affd` | 76 → 79 | W | exit 0 |
| 11 | `call_cd12e37be976402b88738d9c74050c39` | 83 → 86 | W | exit 0 |

### R02 call ledger

| # | Outer call ID | Call → return line | Class | Returned shell status |
|---:|---|---|---|---|
| 1 | `call_28dd71fe420e42c49d3a873a9f00bc99` | 13 → 16 | W | exit 0 |
| 2 | `call_4c8a10ab42bd4671b09aa22d22e8354e` | 18 → 21 | W | exit 127 |
| 3 | `call_920f48d9d63a48118fc57ea5c802c86d` | 23 → 26 | W | exit 0 |
| 4 | `call_bdf05645da3d4f258881098600378972` | 28 → 31 | W | exit 0 |
| 5 | `call_375a3acab67f48328f00b61895317222` | 33 → 36 | W | exit 0 |
| 6 | `call_2074b0d09a9340828b16c876d9d44a42` | 42 → 46 | W | exit 0, exit 127 |
| 7 | `call_f10f2220dd054529b483f74db84156b4` | 50 → 54 | W | exit 0, exit 0 |
| 8 | `call_d98c3defe15547dcbdc97744bbe69e0b` | 58 → 60 | W | session 95157 |
| 9 | `call_97849feabde84f7d9e9cc8de6661e5e3` | 65 → 68 | D | exit 2, exit 1 |
| 10 | `call_1e9c311108324d1789ac68aa68fa9477` | 76 → 78 | W | session 48087 |
| 11 | `call_21615342269247258049df376076dd2d` | 83 → 86 | D | exit 1, exit 0 |
| 12 | `call_b5b5c1d66ad349e3850e3cc4512a02ff` | 90 → 93 | W | exit 0 |
| 13 | `call_c72c7437a51f4a27a62da059e7d3f886` | 97 → 99 | W | session 55434 |
| 14 | `call_7e79ae5a3019460aaa4576d8de49b16e` | 104 → 107 | D | exit 1, exit 0 |
| 15 | `call_48c81015e06d4099abbd9f4fa68ec3e7` | 111 → 113 | W | session 45639 |
| 16 | `call_4ff47ba419b24161900093611beb52bd` | 117 → 120 | P | session 45639, exit 0 |
| 17 | `call_290df4f178a14fbaa29564f58ccac25d` | 127 → 130 | D | exit 0, exit 0 |
| 18 | `call_9185ed07db6a4f90bf07b1cf5fe0f12e` | 134 → 137 | W | exit 0 |
| 19 | `call_2e3a6355fba14c168633d1e49e5cbd66` | 141 → 143 | W | session 80469 |
| 20 | `call_30fd6352ffc84531b83cc35d2aeeedd7` | 147 → 150 | W | exit 0 |
| 21 | `call_0c1fd0c59a7c4cb0bc5ca7c82d7029ff` | 155 → 158 | D | exit 0, exit 0 |
| 22 | `call_d00691a6638e41e39196af7750002b0d` | 164 → 166 | W | session 44574 |
| 23 | `call_292b0d0c957d401e9b52e1e0f2f568f1` | 171 → 174 | W | exit 0, exit 0 |
| 24 | `call_ddf563b1e48349898c25f0b3bf482d1e` | 178 → 181 | W | exit 0 |
