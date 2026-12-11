# Independent review C — adc-022 (four items)

Reviewer: review-c2 (did not write the tasks). Date: 2026-12-11.

Scope: the two **Bugfix** items, the single **问题排查与诊断** item, and the single
**依赖升级与迁移** item in `adc-022_提示词_1211.md`.

Evidence read: the prompt, `README.md`, `capacity.md`, `baseline-review.md`,
`architecture.json`, `logs/`, and the frozen source under `dptrain/`,
`tests/`, `benchmarks/`, `legacy/` (to verify observable behaviour and budgets).
Not read: `p5-analysis.md`, `accept_*.py`, `p6-*.json`, `/tmp/adc022-p*`,
`review-a.md`, `review-b.md`, the skill directory.

Method: (a) prompt-only readback first; (b) simplest complete solution and
whether it meets every stated condition; (c) H1/H2/H3 with a concrete event
sequence; (d) P9 independence; (e) budget and ambiguity. Baseline probes were
run only to check the frozen behaviour/budgets, never to invent requirements.

---

## Item 1 — Bugfix 1: atomic commit of a logical step

### (a) Reader readback (prompt only)

**Current behaviour reported by the prompt.** A logical step can partially
advance: the parameter update has already taken effect, then the ledger or a
downstream confirmation raises and the process exits; retrying the same logical
step updates again and charges again; the checkpoint's model and ledger
contradict each other.

**Trigger.** A failure at any of the three named commit stages ("提交前",
"更新后", "记账后"), followed by process exit and a retry of the same logical
step.

**Required output.** One logical step's model, momentum, noise consumption and
ledger must either all commit or all remain unchanged. A retry after failure
must be equivalent to one successful commit. The checkpoint must be
independently auditable.

**Failure semantics.** On a failure at any stage, no observable state may
advance (params, momentum, step, noise consumption, ledger, checkpoint); the
error is surfaced; the same logical step can be retried; an already committed
step must not be applied/charged twice.

**Metric / pass line (exact).** "在提交前、更新后、记账后各注入两次失败：最终模型与无注入运行逐元素差不超过 1e-12，账本只包含成功提交的步骤，检查点可被独立审计。提交路径额外开销不超过单步耗时的 10%，检查点不超过 256 KiB。"

**Two-reading ambiguities (with distinguishing input).**

1. *Failpoint schedule.* "各注入两次失败" can mean (i) the same logical step is
   failed twice at each stage and succeeds on a later retry, or (ii) two
   different steps each fail once at each stage. Distinguishing input: one step
   with the `after accounting` injector armed for two consecutive attempts. Under
   (i) the third attempt succeeds and the final model equals the clean run;
   under (ii) the step is skipped and the final model has one fewer update. The
   prompt does not say which.
2. *What "检查点可被独立审计" proves.* No fields or check relation are given.
   Distinguishing input: a checkpoint that stores `step` and a list of
   `(step,q,sigma)` ledger entries but no `delta`/orders. An audit can print it,
   but cannot recompute the stored ε; the prompt does not say whether that is
   auditable.
3. *Scope of "提交路径额外开销".* If a durable checkpoint write is part of the
   commit path, the frozen baseline writes a 144-parameter checkpoint in
   ~0.12–0.31 ms while a single default step is ~0.6–0.8 ms, i.e. 20–50 %, not
   ≤10 %. If the checkpoint write is outside "commit path", the budget is easy.
   A per-step full checkpoint and the 10 % cap are in direct tension, and the
   prompt does not resolve it.
4. *"进程退出" vs injected exception.* The current behaviour mentions process
   exit; the acceptance only describes "注入 ... 失败". Distinguishing input:
   `kill -9` after the in-memory update but before the next checkpoint. An
   in-memory copy-on-write rollback cannot run on `SIGKILL`; the old checkpoint
   is still consistent and a retry replays the step, but the prompt never says
   whether the failed step must be recovered or merely replayed.
5. *Checkpoint size vs run length.* "检查点不超过 256 KiB" has no step count.
   Distinguishing input: 8 committed steps vs 2048 committed steps with a
   per-step ledger entry. At 144–8448 parameters the former is ~2–140 KB; a
   long per-step ledger can exceed 256 KiB.

### (b) Simplest complete solution

Stage the whole commit: a committed-step set plus copies of
`(params, momentum, step)` and the accountant/ledger entry; apply/charge only
on the staged copy; on any exception discard the staged copy; publish all four
owners together at the end; make retry check the committed-step set (or rely on
deterministic keyed noise and unchanged step). Add a checkpoint containing
params, momentum, step, sampler state and the committed-step ledger, with atomic
replace; make `audit` recompute ε from the ledger and compare step/params.

Does it satisfy every condition?

- The six in-process injections, exact 1e-12 model equality, ledger-only-committed
  and idempotent retry: yes, with the caveat that `optimizer.step`, the
  sampler cursor and `accountant.attempted/last_q` must be in the staged set,
  not just `params`.
- "进程退出": only if the state that matters is already durable or the replay
  from the last checkpoint is accepted. The prompt does not test restart, so a
  pure in-memory copy-on-write solution can pass the enumerated acceptance while
  not providing crash atomicity.
- 10 % overhead: yes for a copy-on-write commit of 144–8448 floats and a small
  ledger append; **not** if a full checkpoint is written per step.
- 256 KiB: yes for the frozen default model (params 144 float64 = 1.15 KB;
  with momentum and sampler state a few KB); not specified for long ledgers.

So the simplest solution passes the *literal* acceptance only under the
narrow reading "in-process injection, checkpoint at explicit save". The gap
between that and "process exit" is a real prompt weakness, not evidence of
extra difficulty.

Frozen-baseline event sequence (probe):

```
clean step:            step=1, attempted=1, eps=107.354, params_norm=0.2137
inject after_apply:     raises; step=1, attempted=1, params moved 0.1441
retry same plan:        step=2, attempted=2, eps=203.195,
                        ||params - clean||_inf = 0.142996
inject before_apply:    raises; step=0, attempted=1, params moved 0
retry same plan:        step=1, attempted=2, eps=203.195, model == clean
inject after_charge:    raises; step=0, attempted=1, params moved 0
retry same plan:        step=1, attempted=2, eps=203.195, model == clean
checkpoint after failed after_apply: step=1, spent_epsilon=107.354, 2046 B
```

The first row pair is the model/ledger atomicity failure; the second and third
are the ledger-only failure (model is clean but ε doubles). Both are directly
observable.

### (c) H1 / H2 / H3

**H1 — hard reasoning constraint: 困难 (low end), pass.**

Exact quote: "请让一个逻辑步的模型、动量、噪声消耗与账本要么一起提交、要么保持原样；失败后重试同一逻辑步，结果与一次成功提交相同。"

Why it is hard enough: the atomic boundary spans four state owners with
different existing mutation points (`SGD.apply` mutates params/momentum/step;
`Accountant.charge` mutates attempted/last_q; `noise` consumption; the
checkpoint). The three failure points are inside that boundary, and a retry
must be exactly equivalent to one success. A solution that rolls back only
`params` passes the "model looks unchanged" eyeball test but fails: after
`after_apply`, `optimizer.step` is already 1 and the sampler has advanced, so a
new plan retry applies the next step; after `after_charge`, `attempted` is
already 1. It is not 地狱: a standard staged/copy-on-write transaction is enough
and no concealed numerical phenomenon exists.

Concrete counterexample (baseline): fail once at `after_apply`, then retry the
same plan. The second application moves the model by 0.142996 relative to the
clean run and charges twice (ε=203.195 vs 107.354). A "restore params only"
fix leaves step=1 and the committed-step identity inconsistent, so the retry
either double-applies or skips a step.

**H2 — domain integration: 困难, pass.**

Exact quote: "一个逻辑步的模型、动量、噪声消耗与账本" / "检查点里的模型和账本也互相矛盾。"

Why: the invariant must be carried through `commit` (params/momentum/step),
`account` (attempted count and per-step charge), `state` (checkpoint schema and
atomic replace), `noise` (whether a failed attempt consumed a draw) and the
`Engine` orchestration/CLI retry. It is not a one-function patch: the baseline
has no per-step ledger at all, so a new committed-step record and a new
checkpoint field are required; `audit` must know how to read it. This is real
domain integration, though the modules are small.

Event sequence: `after_charge` failure leaves `attempted=1`, `step=0`, params
unchanged. The model is clean, but the only durable artifact (`Engine.save`)
writes `step=0` and `spent_epsilon=107.354` while the in-memory ledger says one
attempt; a later successful commit of the same step writes `step=1` and
`spent_epsilon=214.7`, i.e. one logical step, two charges. Fixing this requires
the ledger, not just `SGD`.

**H3 — key design trade-off: 困难, pass.**

Exact quote: "要么一起提交、要么保持原样" together with "检查点可被独立审计。"

Two reasonable routes:

- **A. Copy-on-write / staged publish.** Snapshot the four owners, compute on
  copies, publish atomically after the last stage; on failure discard. Small,
  fast; a hard process exit loses the staged work but the old checkpoint is
  consistent and the step can be replayed.
- **B. Write-ahead intent + commit marker.** Append an intent record (step,
  plan id, noise key, q) before mutating, apply, append a commit record; on
  recovery, roll back or replay from the marker. Survives a process exit
  mid-step, but adds a durable append to the commit path and must handle a
  torn/duplicate record.

The choice affects correctness under the prompt's own "进程退出" language: A
without a journal does not recover a committed step that was not checkpointed;
B does. It also affects the 10 %/256 KiB budget: a per-step full checkpoint is
too slow, while a small journal append fits. This is not an arithmetic
equivalence.

### (d) P9 — at least two independently failing outcomes

Pass. Two independent observable failures exist in the frozen baseline:

1. **model/momentum advance without the ledger** — `after_apply`: params move
   0.1441, `step=1`, `attempted=1`; retry double-applies and the final model
   differs by 0.143 from the clean run.
2. **ledger advances without the model** — `before_apply` or `after_charge`:
   params are clean (`moved=0`), but `attempted=1`; retry charges again and
   ε=203.195 for one logical step.

The checkpoint inconsistency is a third symptom. The two failures have
different owners (optimizer vs accountant) and a fix for one does not
automatically fix the other.

### (e) Budget plausibility and prompt leakage/ambiguity

**Budget.** At the frozen default (144 params, batch 64) a step is ~0.6–0.8 ms
and a checkpoint save is ~0.12–0.31 ms (`logs/step-time.log`,
`logs/bench.log`). A copy-on-write transaction plus a per-step ledger append is
well inside 10 %; a full checkpoint per step is 20–50 % and violates it. A
transaction object is a few hundred bytes to a few KB, so 256 KiB is
comfortable for 8–20 steps and 144–8448 parameters; it is not defined for long
runs. The budget is plausible only with an explicit "commit path excludes
durable checkpoint" or "journal append" reading.

**Leakage.** No file/function names, formulas or repair locations are given.
"模型、动量、噪声消耗与账本" is domain state, not an implementation hint. The
three named failure points are a business acceptance schedule, not a code
location. No leakage found.

**Ambiguities.** The failpoint schedule, the definition of "independent audit",
the scope of the 10 % overhead, and "process exit vs injected exception" are
material. In particular, the simplest in-memory solution can pass the stated
injection tests without providing crash atomicity; the prompt should say which
it accepts.

**Verdict for Item 1: H1/H2/H3 all at least 困难; P5 pass (low end).** The
10 %/256 KiB/process-exit combination should be tightened before delivery.

---

## Item 2 — Bugfix 2: noise amplitude / sensitivity unit

### (a) Reader readback (prompt only)

**Current behaviour reported by the prompt.** With noise multiplier 1.1, after a
dozen steps the parameter norm and loss keep rising and there is almost no
learning; lowering the multiplier to 0.1 barely trains, but the ledger still
reports ε for 1.1. Logs do not show the injected noise magnitude, so a caller
cannot tell whether "reported privacy cost" and "actually released value" are
the same unit.

**Trigger.** Batch 64, clipping norm 1.0, multiplier 1.1, ~20 steps; also the
1.1→0.1 workaround.

**Required output.** The noise amplitude, clipping norm and released update
must use one sensitivity unit; the training record must expose a checkable
average noise magnitude.

**Failure semantics.** No explicit error path; the pass conditions are numerical
and training-quality metrics.

**Metric / pass line (exact).** "批 64、裁剪 1.0、乘子 1.1 时，实测幅度与报告值的相对误差不超过 1%；20 步后损失不高于同配置无噪参照的 1.5 倍且不再持续上升；账本 ε 与独立参照差不超过 1e-6。单步耗时增加不超过 10%，峰值内存不超过 16 MiB。"

**Two-reading ambiguities (with distinguishing input).**

1. *What is "平均噪声幅度".* It can be the per-coordinate mean absolute
   deviation, the per-coordinate standard deviation/RMS, or the L2 norm of the
   whole noise vector. Distinguishing input: one corrected step at batch 64,
   clip 1.0, sigma 1.1. The per-coordinate std is 0.0171875; the per-coordinate
   mean |n| is 0.013718; the L2 norm over 144 coordinates is 0.206; over 8224
   coordinates is 1.559. A report of "0.0172" and a measurement of mean |n|
   differ by ~20 %, failing the 1 % line despite a correct implementation.
2. *What is "实测幅度" and over how many samples.* A single finite sample cannot
   estimate a standard deviation to 1 %. Distinguishing input: 144 parameters ×
   20 steps vs 8224 parameters × 20 steps. For mean |n|, the relative standard
   error is ~6.3 % at 144 coordinates, ~1.4 % at 2880 samples, ~0.83 % at 8224
   coordinates and ~0.19 % at 164,480 samples. The prompt names only "批 64";
   it never names the model/dataset size or the number of steps used to average
   the amplitude. At the README default (16 classes × 8 dim = 144 parameters)
   the 1 % condition is not reliably achievable by a correct implementation.
3. *"同配置无噪参照".* The dataset size, classes, dim, lr and seed are not
   specified. Distinguishing input: the demo load (n=512, 16×8, seed 7) vs the
   benchmark load (n=2048, 256×32, seed 12); both are "same config" for
   different readers, and the loss ratio and 16 MiB peak differ.
4. *"不再持续上升".* No window, tolerance or trend rule is given. Distinguishing
   input: a noisy loss sequence with a +0.01 uptick at step 19 vs a flat last
   five steps; the prompt does not say which passes.
5. *The current "账本按 1.1 报告" symptom is not reproducible through the
   default CLI.* In the frozen baseline, changing `--sigma` changes both the
   injected noise and the accountant's sigma; at sigma 0.1, 20 steps, the
   reported ε is 1928.335, not 1.1. The 1.1 report only appears if a caller
   injects a separate `Accountant(sigma=1.1)` into `Engine` while setting
   `EngineConfig.sigma=0.1`:
   `report sigma 1.1, eps 5.0615` with injected std 0.1/64. Distinguishing
   input: `dptrain train --sigma 0.1` (reports 0.1) vs
   `Engine(..., accountant=Accountant(sigma=1.1))` with config sigma 0.1
   (reports 1.1). The prompt says "当前入口" but relies on the second path
   without saying so.

**Frozen-baseline evidence.** At sigma 1.1, batch 64, 20 steps:
loss 2.787 → 18.908, params norm 5.48 → 45.00, reported ε 5.0615. At sigma 0.1:
loss 2.787 → 2.519, params norm 0.21 → 4.09, reported ε 1928.335. The injected
per-coordinate noise at sigma 1.1 is 1.1 (the `sigma*clip` scale), while the
mean-release noise for sensitivity clip/batch is 1.1/64 = 0.0171875: a 64×
scale error. The baseline's own `noise.released_noise_std(sigma, clip, batch)`
returns exactly the intended 0.0171875, so the defect is the use of the
clipped-sum scale on the averaged update.

### (b) Simplest complete solution

Use the mean-release scale in both noise injection paths (`Engine._commit` and
`_shard_worker`): `noise * (sigma*clip/batch)`, and report the average
magnitude. This is effectively the existing `released_noise_std` helper.

Does it satisfy every condition?

- Training quality: with the corrected scale, my probe gives loss 2.714 → 2.028
  at the demo load (ratio 1.004 to the noiseless reference) and 5.573 → 5.497
  at the benchmark load (ratio 1.002); "≤1.5× and not rising" is easy.
- Ledger ε vs independent reference: already true in the frozen baseline
  (`epsilon_fixed` vs Decimal differ by 8.9e-16 at 20 steps, 2.3e-13 at 12
  steps), so this clause is a no-op for the fix.
- 10 % step time and 16 MiB: the scale change adds nothing; my batch-64,
  8224-parameter step trace peaks at 8.48 MiB, and the 144-parameter default is
  much smaller. Plausible.
- The 1 % amplitude line: **not reliably satisfiable at the default 144
  parameters / 20 steps** (relative standard error 6.3 % for mean |n|, 5.9 %
  for std). It becomes plausible only at the benchmark 8224-parameter model
  (0.78–0.83 % for one step) or by averaging many steps (0.19 % for 20 steps).
  The prompt does not fix the load, so the simplest correct solution can fail
  the stated metric.
- The "ledger reports 1.1 while noise is 0.1" symptom: the simplest scale fix
  does not unify a *separately injected* accountant. If that path is in scope,
  the commit must derive the injected sigma from the accountant (or reject a
  mismatch); that is an additional config-consistency requirement not stated
  in the metric.

The core repair is a one-line scale change plus a report field. The task is
not "hard" in the sense of interacting constraints; the rest is metric design.

### (c) H1 / H2 / H3

**H1 — hard reasoning constraint: 不足困难, fail.**

Exact quote: "请统一噪声幅度、裁剪范数和发布更新量三者的敏感度口径，并在训练记录中给出可核对的平均噪声幅度。"

Why: there is exactly one substantive relation to repair: the released update
is a mean of clipped gradients, so its sensitivity is `clip/batch`, and the
noise must be scaled by `sigma*clip/batch` instead of `sigma*clip`. Once the
64× discrepancy is measured (one probe), the fix is one expression in two call
sites. No interacting state, no partition/topology invariant, no failure
schedule. A "snapshot" of the current behaviour is: sigma 1.1, 20 steps →
loss 18.9, params norm 45; divide the injected noise by 64 → loss 2.03, params
norm ~2. The one-line change is visible from static reading of `_commit`; the
probe only confirms the factor.

Concrete counterexample that is *not* independent difficulty: a solver could
"fix" the loss by shrinking the injected noise but keep the ledger at 1.1; the
loss passes while the amplitude/report line fails. That is a wrong solution,
not a hard constraint; and the default engine already couples the two sigmas,
so the prompt's own reproducibility is in doubt.

**H2 — domain integration: 不足困难, fail.**

Exact quote: "在训练记录中给出可核对的平均噪声幅度" and "账本 ε 与独立参照差不超过 1e-6。"

Why: the change is local to noise injection (`_commit`, `_shard_worker`) plus a
report field; the accountant, state, plan, merge and checkpoint are untouched.
There is no cross-module state to reconcile: the baseline accountant already
uses `config.sigma` and already matches the independent reference to <1e-12.
The only integration issue is the optional custom-accountant decoupling, and
the prompt never asks for it explicitly. This is the weakest item of the four
on H2.

**H3 — key design trade-off: 不足困难, fail.**

Exact quote: "统一噪声幅度、裁剪范数和发布更新量三者的敏感度口径。"

The candidate routes are arithmetic-equivalent:

- A: release `mean(clipped grads) + N(0, (sigma*clip/batch)^2)`.
- B: release `(sum(clipped grads) + N(0, (sigma*clip)^2)) / batch`.
For the same per-coordinate Gaussian draw these are identical; the choice is
where to divide by batch. That is exactly the "arithmetic-equivalent routes"
the rubric excludes. Reporting mean |n| vs std is not a correctness route; it
only changes which number is printed (and can fail the 1 % line either way).

There is no second reasonable route with a different correctness consequence.
H3 fails.

### (d) P9 — at least two independently failing outcomes

**Fail (weak).** The frozen baseline has one genuine root cause: the 64× noise
scale. The two training symptoms (loss/params rising and the intended amplitude
mismatch) are both the same root cause; fixing the scale fixes both. The third
criterion ("账本 ε 与独立参照差不超过 1e-6") already passes in the baseline
and therefore cannot fail independently. The "ledger reports 1.1 while noise is
0.1" symptom is a second, independent outcome only on the undocumented
custom-accountant path; on the default CLI path, lowering sigma lowers the
reported ε to 0.1 (ε=1928.335), so the stated symptom is not reproducible.
Thus the item has at most one default-entry failing outcome, not two.

### (e) Budget plausibility and prompt leakage/ambiguity

**Budget.** 10 % step time is trivially met (one multiplication and a report
reduction). 16 MiB is plausible at batch 64: traced peak 8.48 MiB at 2048×32×256
(8224 parameters); the 144-parameter demo is far below. But the 1 % amplitude
line is statistically fragile at the default load (see (a) item 1–2); the
prompt must either fix a large enough parameter count or state the averaging
window. The ledger ε line is already satisfied and is not a meaningful budget.

**Leakage.** "统一噪声幅度、裁剪范数和发布更新量三者的敏感度口径" is close
to naming the repair (align to the mean sensitivity) but does not give the
formula, file or function; "平均噪声幅度" is a business output field. No code
location or algorithm is leaked. The bigger issue is factual reproducibility,
not leakage.

**Ambiguities.** (i) the load (dataset/classes/dim/lr/seed) for all metrics;
(ii) mean |n| vs std vs L2 for "平均噪声幅度"; (iii) the sample size for the
1 % comparison; (iv) "不再持续上升"; (v) the custom-accountant path behind the
"ledger 1.1" symptom; (vi) whether the ledger sigma must follow the injected
sigma or the injected sigma must follow the accountant.

**Verdict for Item 2: H1/H2/H3 all 不足困难; P5 fail.**

---

## Item 3 — 问题排查与诊断: cross-epoch noise repetition

### (a) Reader readback (prompt only)

**Current behaviour reported by the prompt.** In a long noise audit, steps at
the same position in each epoch use exactly the same noise vector. Single-step
logs, loss curves and the ledger are normal; only a cross-epoch comparison or a
same-seed replay reveals it. The ledger assumes independent noise, so that
assumption is false.

**Trigger.** Any run longer than one epoch; e.g. 512 records with batch 64 gives
8 local steps per epoch, so step 0 and step 8 both have local step 0. The audit
load is 1000 steps and 2048 parameters.

**Required output.** Noise for any two different logical steps must differ.
Retrying the same logical step must reproduce the same noise; after resume,
continued steps must not repeat any earlier step; changing the parameter-shard
layout must not change the value at the same step and parameter position.

**Failure semantics.** No explicit error path; the acceptance is an audit
invariant (duplicate pairs, post-resume overlap) plus resource limits.

**Metric / pass line (exact).** "1000 步、2048 个参数的审计中重复噪声对数为 0；恢复后继续 200 步不得与之前任何一步重复。修复后单步耗时增加不超过 15%，审计记录不超过 16 MiB。"

**Two-reading ambiguities (with distinguishing input).**

1. *What is "审计记录".* It can be the raw noise vectors, a set of per-step
   hashes, a stream of keyed draws, or a summary. Distinguishing input: 1000
   steps × 2048 parameters stored as float64 is 15.625 MiB; the resume test adds
   200 steps, so 1200 × 2048 × 8 = 18.75 MiB, which exceeds 16 MiB if the record
   covers both phases. Per-step SHA-256 or float32 stays far below the cap.
   The prompt never says which artifact is measured, nor whether the 16 MiB
   includes the 200 resumed steps.
2. *What counts as a duplicate pair.* Full-vector byte equality, same key, or
   same first N coordinates? Distinguishing input: two steps that share the
   first 1024 coordinates but differ in the rest; a prefix comparison calls
   them duplicates, a full-vector audit does not. The prompt only says "完全相同的噪声向量" in the current-behaviour paragraph, which suggests full-vector
   equality, but the metric says "重复噪声对".
3. *What "恢复后" restores.* The frozen baseline checkpoint stores params and
   step but not sampler state; a resumed run can restart the epoch. The
   prompt does not say whether the 200-step comparison starts from a
   checkpoint that also restores the sampler cursor and the previous noise
   record, or from a fresh sampler with only the step counter continued.
   Distinguishing input: resume at step 16 with sampler epoch reset to 0 — the
   same plan records reappear, but a global-step key still prevents noise
   duplication; an `(epoch, local_step)` key repeats.
4. *"单步耗时增加不超过 15%"* has no measurement protocol (median, repeats,
   warm-up) and does not say whether audit recording is inside the step.

**Frozen-baseline evidence.** `noise_vector(seed, key, size)` is called with
`plan.local_step` in `Engine._commit` and in `_shard_payload`; `local_step`
resets to 0 each epoch. With 512 records / batch 64 (8 local steps per epoch),
1000 generated 2048-vectors contain 8 distinct vectors and 62,000 duplicate
pairs. With key = global step, all 1000 are distinct. Raw float64 for 1000 steps
is 15.625 MiB; for 1200 steps it is 18.75 MiB.

### (b) Simplest complete solution

Pass the global logical step as the key instead of `local_step` in both call
sites (`_commit` and `_shard_payload`), and make the audit record hold a
per-step hash (or float32) plus the step id. The checkpoint already stores
`optimizer.step`, so a resumed run continues with a new step number.

Does it satisfy every condition?

- "任意两个不同逻辑步的噪声都不同": yes; distinct integer keys give distinct
  PCG64 streams (probabilistically, and byte-distinct in the 1000-step probe).
- "重试同一逻辑步可复现": yes; the same plan step regenerates the same vector.
- "断点恢复后不与恢复前重复": yes, provided the checkpoint's step is
  monotonic; the frozen `Engine.load` restores `optimizer.step`, and
  `Engine.next_plan` uses it.
- "参数分片布局改变时...取值不变": yes; `noise_for_range` slices the same
  full vector and the key is layout-independent.
- +15 % step time: the key substitution adds nothing; recording a 2048-float
  hash per step is ~0.02 ms, negligible against a ~0.8 ms step.
- 16 MiB: a hash/float32 audit is far below; raw float64 for 1000 steps is
  15.625 MiB, but raw float64 for 1000 + 200 steps is 18.75 MiB and fails. The
  simplest complete solution therefore must choose a compact record, which is
  an acceptance-definition issue rather than extra intellectual difficulty.

The "diagnosis" is: the key is a per-epoch local counter; change it to the
global logical step. The prompt essentially states the symptom and the fix
domain; the code search is short.

### (c) H1 / H2 / H3

**H1 — hard reasoning constraint: 不足困难, fail.**

Exact quote: "请定位并修复，使任意两个不同逻辑步的噪声都不同；同时保持重试同一逻辑步可复现、断点恢复后不与恢复前重复、参数分片布局改变时同一步同一参数位置的取值不变。"

Why: the visible contract is a single keyed value: same logical step → same
vector; different logical step → different vector. The baseline already has an
addressable noise generator and an addressable shard slice; only the key
argument is wrong. The prompt names the symptom ("每个 epoch 中位置相同的步骤
用到了完全相同的噪声向量"), which points directly at `local_step`. The three
extra conditions (retry, resume, shard) are satisfied by the same global step
key; no state machine or numerical invariant is needed. A competent solver can
read `noise_vector`/`_commit` and make the change without a probe that changes
the design.

Concrete event sequence: step 0 (epoch 0, local 0) and step 8 (epoch 1, local 0)
both call `noise_vector(seed, 0, 2048)`; the vectors are byte-identical. Step 1
(step 1, local 1) and step 9 (step 9, local 1) are likewise identical. In 1000
steps this yields 62,000 duplicate pairs. Replacing `local_step` with `step`
yields zero.

**H2 — domain integration: 不足困难, fail.**

Exact quote: "断点恢复后不与恢复前重复、参数分片布局改变时同一步同一参数位置的取值不变。"

Why: the affected chain is `plan` (step identity) → `noise` (keyed generator) →
`commit`/`_shard_worker` (two call sites). `state` already stores the step; the
sampler cursor is not part of the required output. No ledger, accounting,
optimizer schema or checkpoint format change is needed. The shard-layout
invariant is already implemented by `noise_for_range`; the fix does not
integrate a new module. This is a local key repair.

**H3 — key design trade-off: 困难, pass.**

Exact quote: "重试同一逻辑步可复现、断点恢复后不与恢复前重复。"

Two reasonable routes:

- **A. Key by the global logical step** (`plan.step`): stateless, retry-safe,
  resume-safe as long as step is monotonic, shard-invariant.
- **B. Key by `(epoch, local_step)`** or by a per-epoch counter: this is the
  most natural fix for the observed cross-epoch duplicate, and it fixes the
  reported symptom. But after a resume where the sampler restarts at epoch 0 /
  local 0 while the optimizer step continues, the key repeats and the resumed
  step duplicates step 0. It fails the explicit "恢复后...不得重复" condition.
- **C. A persistent noise stream/counter advanced only on commit**, with the
  counter in the checkpoint: also correct, but a failed attempt must not
  consume a draw.

A is one line; B is the trap that the prompt's own symptom invites; C is a
heavier but valid design. The choice affects correctness on the resume test, so
this is a genuine design tradeoff (though the correct route is simple).

### (d) P9 — at least two independently failing outcomes

Pass (weakly). Two distinct scenarios fail independently:

1. **Cross-epoch duplicate**: step 0 vs step 8, 62,000 duplicate pairs at 1000
   steps; only a cross-epoch comparison sees it.
2. **Resume duplicate**: after a checkpoint/resume, a per-epoch local key
   repeats step 0's noise; the single-run logs and ledger are normal.

They share the same root cause (key domain), but they are separate observable
outcomes; a fix that only rekeys by epoch passes (1) and fails (2). A third
outcome, shard-layout dependence, would appear if a solver keys per shard; the
frozen baseline already passes it, so it is a regression guard rather than an
independent baseline failure.

### (e) Budget plausibility and prompt leakage/ambiguity

**Budget.** +15 % step time: the key change is free; hashing 2048 floats per
step is ~0.02 ms against ~0.8 ms (2.5 %), so plausible. 16 MiB: raw float64 for
1000 steps is 15.625 MiB, leaving only 1.15 MiB; the 200-step resume pushes a
raw 1200-step record to 18.75 MiB, over the cap. A hash/float32 record is
comfortable. The budget is plausible only for a compact audit representation;
the prompt must define "审计记录" and whether it spans the resume.

**Leakage.** The prompt states the symptom ("same-position steps in each epoch
use identical noise") and the required invariant, but no file/function/formula.
The symptom strongly narrows the search to the noise key; that is acceptable
for a diagnosis item, but it is also why H1/H2 are thin.

**Ambiguities.** (i) audit-record content and period; (ii) duplicate definition;
(iii) what state is restored on resume; (iv) the timing protocol; (v) the
16 MiB vs 1200-step raw record contradiction.

**Verdict for Item 3: H1/H2 不足困难, H3 困难; P5 fail.**

---

## Item 4 — 依赖升级与迁移: legacy v1 checkpoint migration

### (a) Reader readback (prompt only)

**Current behaviour reported by the prompt.** The old checkpoint stores only
params, the step number and one already-spent ε; a companion record holds the
then-current inclusion rate, noise multiplier and δ. The current entry can read
the params, but after restore the ledger starts from zero; continuing also
diverges from the original run because optimizer and sampling state are
missing.

**Trigger.** Load a v1 file at step 12 (spent ε 2.5) and continue 3 steps; also
load version-mismatch, truncated or field-conflict files.

**Required output.** A new checkpoint format plus legacy migration: restore
params and step; give explicit semantics for missing optimizer state; the
ledger must be at least the old spent ε and must not under-report without
basis. Version mismatch, truncation or field conflict must reject the whole
file and leave the current training state unchanged.

**Failure semantics.** Bad file → whole-file rejection, no partial mutation.
Missing fields → a defined default/ migration semantic, not silent zeroing.

**Metric / pass line (exact).** "用随附的旧夹具和 3 个截断/冲突变体验证：迁移后继续 3 步与同参数同计划的连续运行差不超过 1e-12，报告 ε 不低于 2.5；单次迁移中位耗时不超过 10 ms，迁移后检查点不超过 256 KiB。"

**Two-reading ambiguities (with distinguishing input).**

1. **The three bad variants are not supplied.** The frozen `legacy/` directory
   contains `run-a-v1.npz`, `run-a-v1.json`, `truncated-v1.npz` and
   `README.md`. `truncated-v1.npz` is not a valid zip (`BadZipFile`); there is
   no version-mismatch fixture and no field-conflict fixture. The prompt says
   "用随附的旧夹具和 3 个截断/冲突变体验证". A reader can construct two more
   variants, but then "随附" is false and the exact acceptance cannot be run
   from the shipped project. Distinguishing input: a version=99 npz vs a
   sidecar/`meta` q conflict; only the first is a stock test (`state.load`
   already rejects unknown versions), the second has no fixture or definition.
2. **Ledger floor vs recomputation.** The v1 sidecar records q=0.125,
   sigma=0.1, delta=1e-5, steps=12 and spent ε=2.5. The frozen accountant
   computes 1161.606 for 12 steps at that q/sigma. Two reasonable readings:
   (A) preserve 2.5 as an opaque prior/floor and add the new steps; (B) recompute
   12 steps from the sidecar (1161.606) and take `max(2.5, recomputed)` because
   otherwise the new ledger is "凭空少报" relative to its own accounting.
   Distinguishing input: the supplied fixture itself; reading A reports ~2.5–323
   after 3 more steps, reading B reports ~1161–1370. The stated test is only
   "ε 不低于 2.5", so both pass and the correctness difference is hidden.
3. **What "同参数同计划的连续运行" is.** The v1 file has no sampler state,
   momentum, lr or beta. A "continuous run" can mean (i) the original
   uninterrupted v1 run's steps 12–14 (unavailable: its trajectory and sampler
   state were not saved), or (ii) a newly constructed run from the v1 params at
   step 12 using a replayed plan and an explicit missing-state semantic.
   Distinguishing input: beta=0 (the frozen default) vs beta=0.9. With beta=0.9
   the old momentum is unrecoverable and no migration can meet 1e-12; with
   beta=0 zero momentum works. The prompt does not state which optimizer
   configuration the reference uses.
4. **How the plan is reconstructed.** The sidecar has batch=64 and q=0.125,
   which implies n=512; seed=7. A plan for step 12 can be produced by replaying
   the sampler through 12 steps, or by starting a fresh epoch at step 12. These
   produce different records and hence a different 3-step trajectory.
   Distinguishing input: legacy step 12 is epoch 1 / local step 4 in a replayed
   sampler; a fresh sampler starts epoch 0 / local step 0. The prompt says "同计划"
   but not which plan the migration must restore.
5. **"缺失的优化器状态要有明确语义".** "Explicit" to whom? The prompt accepts any
   documented semantics, but the 1e-12 continuation equality effectively
   requires the reference to use the same semantics (zero momentum for the
   frozen beta=0 fixture). If a solver documents momentum=0 but the evaluator's
   continuous reference uses the old momentum, the item is unsatisfiable.
6. **Sidecar association.** "旁边记录着" is not a path/lookup rule. Distinguishing
   input: `run-a-v1.npz` copied alone to `/tmp` (no JSON) vs with
   `run-a-v1.json`; the prompt does not say whether the JSON is required, optional
   or discovered by basename.
7. **"字段冲突".** No examples: sidecar q vs npz `extra`, step vs ledger length,
   shape vs dataset, spent ε vs q/sigma? Distinguishing input: a file with
   `step=12` but 5 ledger entries; or `spent_epsilon=2.5` but q=1.0; the prompt
   does not define which is a conflict.

**Frozen-baseline evidence.** `legacy/run-a-v1.npz` has 144 params
(16 classes × 8 dim + 16 biases), `step=12`, `spent_epsilon=2.5`; the sidecar
has q=0.125, sigma=0.1, delta=1e-5, batch=64, seed=7, steps=12.
`feature-gaps.log` records "legacy step 12 spent 2.5 engine eps after load 0.0";
`gaps2.log` records "resume step 5 next update diff vs uninterrupted step4
4.190e-01". `logs/bench.log` has checkpoint load 0.12 ms and the new format
would add momentum/sampler/ledger, still far below 10 ms.

### (b) Simplest complete solution

Add a v2 checkpoint containing params, momentum, step, ledger (an opaque legacy
floor entry plus per-step committed entries for new steps), and sampler state
(or the seed/step needed to replay it); add a migration reader for v1 npz +
sidecar JSON:

1. Load npz with `allow_pickle=False`, require version==1, params 1-D float64
   of the expected size, step int ≥0, spent ε finite ≥0.
2. Load the sidecar; validate q∈(0,1], sigma>0, delta∈(0,1), batch positive,
   n=batch/q integral; cross-check `meta.extra.batch/seed` against the sidecar;
   reject any mismatch.
3. Build the v2 state in memory (params, zero momentum with an explicit
   "missing optimizer state = zero" note, step, ledger floor = max(2.5,
   recomputed-from-sidecar?) — this is the ambiguous step).
4. Replay the sampler through 12 steps (or store an explicit replay marker) so
   the continuation plan matches a specified continuous run.
5. Only after all validation, replace the engine state; save atomically; on any
   error leave the engine untouched. Generate/reject the three bad variants
   (truncated, version=99, sidecar conflict).

Does it satisfy every condition?

- Restore params/step, atomic rejection: yes.
- ε≥2.5: yes on either reading; the reading determines 2.5 vs 1161.6, and the
  prompt's only assertion cannot distinguish them.
- 1e-12 continuation: yes if the reference uses zero momentum and the same
  replayed plan; no generic guarantee if beta>0 or if "continuous" means the
  original v1 run.
- 10 ms / 256 KiB: yes for the 144-parameter fixture; a 12-step ledger plus
  512-record permutation and RNG state is only a few KB. 256 KiB is comfortable
  here.
- The 3 bad variants: only one is supplied; the other two must be invented,
  so "随附的 3 个" is not satisfied.

### (c) H1 / H2 / H3

**H1 — hard reasoning constraint: 困难, pass.**

Exact quote: "旧文件必须恢复参数与步号，缺失的优化器状态要有明确语义，账本不得低于旧记录已花的 ε，也不得凭空少报；版本不符、截断或字段冲突的旧文件要整体拒绝且不改动现有训练状态。"

Why it is hard enough: the migration is not a field copy. The old scalar ε
(2.5 for 12 steps) is inconsistent with the frozen accountant's own value for
the same q/sigma (1161.606 for 12 steps); a correct migration must decide
whether the scalar is an opaque floor or a recomputable prior, and that choice
changes future ε. The missing optimizer and sampler state must be given
semantics that still reproduce a continuous run to 1e-12. Rejection must be
all-or-nothing across two files (npz + sidecar) and must not mutate live state.
These constraints interact: seeding the ledger naively from 2.5 while storing 12
per-step q entries would make the ledger's own recomputation jump to 1161.6;
storing only the scalar loses the per-step audit. A solver must design a
representable "legacy aggregate + new per-step" ledger.

Concrete counterexample: legacy fixture step=12, q=0.125, sigma=0.1,
spent=2.5. Reading A (seed 2.5) reports ε≈2.5–323 after the 3-step continuation;
reading B (recompute) reports ε≈1161.6–1370. Both satisfy "ε≥2.5", so the
stated pass line does not decide which is "少报". A naive "restore params and
set accountant.attempted=12" would compute 1161.6 but silently discard the old
2.5 basis; a naive "set spent=2.5" resets the per-step accounting. Neither is
obviously correct from the prompt.

**H2 — domain integration: 困难, pass.**

Exact quote: "请提供新版检查点和旧格式迁移" (with the ledger floor and the
continuation equality).

Why: the change spans `state` (new v2 schema, atomic load/save, sidecar
validation), `account` (opaque legacy ε floor vs per-step ledger and future
composition), `commit` (missing momentum semantics and new checkpoint fields),
`plan` (sampler replay/state for the continuation plan), the `Engine`/CLI entry
and the audit path. This is the broadest of the four items and requires the
modules' state ownership to be extended, not just a local fix.

Event sequence: load the v1 file → current `Engine.load` sets params/step but
the accountant is untouched, so `report()` is ε=0.0 at step 12; then a 3-step
continuation uses a fresh sampler (epoch 0) and zero momentum, so its plan and
trajectory are not the old run's (4.19e-1 divergence in the analogous
resume probe). Fixing only the ledger leaves the plan/momentum divergence;
fixing only params/step leaves the ledger at zero. All three owners must move
together.

**H3 — key design trade-off: 困难, pass (but the prompt under-specifies the
winner).**

Exact quote: "账本不得低于旧记录已花的 ε，也不得凭空少报" and "缺失的优化器状态要有明确语义。"

Two reasonable routes:

- **A. Opaque legacy floor.** Store the old ε=2.5 as an aggregate prior entry;
  new per-step entries compose from it (e.g., report max(2.5, new-accounting) or
  treat the prior as a fixed floor). Preserves exactly what the old file
  claimed; avoids inventing 12 per-step records; but can under-report relative
  to the new accountant's own 12-step value (1161.6), which may violate
  "不得凭空少报".
- **B. Recomputed prior plus floor.** Recompute 12 steps from the sidecar
  q/sigma/delta (1161.606), take max with the old 2.5, and store that as the
  prior; new steps compose from the recomputed RDP. Reports a much larger,
  self-consistent ε; but it changes the old run's stated spend and may be
  considered "凭空多报" if the old 2.5 was authoritative.

The choice changes the reported ε by ~3 orders of magnitude; it is not
arithmetic-equivalent. The same split exists for missing momentum (zero vs
reconstructed) and for the plan (replay to step 12 vs fresh epoch): zero/replay
can meet 1e-12 only if the reference agrees; the other choices fail. So H3 is
genuine, but the prompt does not say which route the acceptance expects.

### (d) P9 — at least two independently failing outcomes

Pass. Three independent outcomes exist:

1. **Ledger reset**: after `Engine.load` of the v1 fixture, ε=0.0 despite the
   recorded 2.5 (`feature-gaps.log` M1 line).
2. **Trajectory divergence**: missing momentum/sampler state gives a 4.19e-1
   difference on the analogous resume, far above 1e-12 (`gaps2.log`).
3. **Bad-file atomicity**: a truncated/conflicting v1 file must not partially
   mutate the live params/step. The stock `truncated-v1.npz` raises before
   mutation, but the version/field-conflict cases and the 3-variant matrix are
   not supplied.

The first two have different owners (account vs optimizer/sampler) and a fix
for one does not fix the other.

### (e) Budget plausibility and prompt leakage/ambiguity

**Budget.** 10 ms: v1 load is 0.12 ms; JSON parse, validation, 12-plan replay
and v2 save are all sub-millisecond at 144 parameters, so 10 ms is plausible.
256 KiB: v2 with 144 params (1.15 KB), momentum (1.15 KB), a 512-record
permutation (4 KB), RNG state (~2 KB) and a 12-step ledger is a few KB; even a
8448-parameter model with momentum is ~135 KB, so plausible for this fixture.
The budget is not defined for a long post-migration ledger, but the item's
fixture is 12 steps.

**Leakage.** The prompt describes the old file's fields ("参数、步号和一个已经
花掉的 ε; 旁边记录着当时的包含率、噪声乘子和 δ"), which is business context
needed to migrate. It does not give a path, function, schema or validation
algorithm. No source-code leakage found.

**Ambiguities.** The material ones are: (i) only 1 of the 3 bad variants is
shipped; (ii) floor vs recompute for ε; (iii) the definition of the
"continuous run" and the missing beta/momentum; (iv) how the plan is
reconstructed without sampler state; (v) sidecar discovery and "field
conflict" definition; (vi) the weak "ε≥2.5" line that cannot distinguish
2.5 from 1161.6. The item is substantive but not acceptance-complete as written.

**Verdict for Item 4: H1/H2/H3 all 困难; P5 pass on difficulty.**
Acceptance is *pending* until the three bad variants and the ε/plan semantics
are supplied; the prompt's own "随附的 3 个截断/冲突变体" is not true of the
frozen project.

---

## Final table: item → H1/H2/H3 → P5

Levels: 不足困难 / 困难 / 地狱 / 待验证. Verdict: pass / fail / pending.
P5 requires all three dimensions at 困难 or above.

| Item | H1 硬推理约束 | H2 领域整合 | H3 关键设计取舍 | P5 verdict |
|---|---|---|---|---|
| Bugfix 1 — atomic commit (model/momentum/noise/ledger) | **困难 / pass** (low end) | **困难 / pass** (commit+account+state+noise+engine) | **困难 / pass** (staged publish vs WAL; crash/overhead) | **pass** (low-margin; acceptance ambiguity on process exit and 10 % scope) |
| Bugfix 2 — noise amplitude / sensitivity unit | **不足困难 / fail** (one 64× scale, two call sites) | **不足困难 / fail** (local noise + report; ledger already passes) | **不足困难 / fail** (mean-noise vs sum-then-divide is arithmetic-equivalent) | **fail** |
| Diagnosis 1 — cross-epoch noise repetition | **不足困难 / fail** (one key substitution; symptom names the cause) | **不足困难 / fail** (noise/plan; checkpoint step already exists) | **困难 / pass** (global step vs (epoch,local_step) vs persisted stream; resume distinguishes) | **fail** |
| Migration 1 — legacy v1 checkpoint | **困难 / pass** (floor vs recompute ε; missing momentum; atomic multi-file rejection) | **困难 / pass** (state+account+commit+plan+CLI) | **困难 / pass** (opaque floor vs recomputed prior; replay vs fresh plan) | **pass\*** (difficulty passes; acceptance pending: only 1 of 3 bad variants shipped, ε/plan semantics unresolved) |

P9 (at least two independently failing outcomes):

- **Bugfix 1: pass** — model/momentum advances without the ledger (`after_apply`,
  model diff 0.143, ε 203 vs 107) is independent of the ledger advancing without
  the model (`after_charge`/`before_apply`, clean model but ε doubles).
- **Bugfix 2: fail/weak** — one root cause (64× scale) drives both training
  symptoms; the ledger criterion already passes in the baseline (Decimal diff
  2.3e-13); the "ledger 1.1" symptom only reproduces on the undocumented
  custom-accountant path (default CLI at sigma 0.1 reports 1928.335).
- **Diagnosis 1: pass (weak)** — cross-epoch duplicate (62,000 pairs) and
  post-resume duplicate are distinct scenarios; an `(epoch,local_step)` fix
  passes the first and fails the second.
- **Migration 1: pass** — ledger reset to 0.0 and trajectory divergence 4.19e-1
  are independent owners; bad-file atomicity is a third outcome (but its
  version/conflict variants are not shipped).

## Bottom line

- **Bugfix 1:** The best of the three short items, but still low-margin.
  The atomicity requirement does span four owners and three failure points, and
  the baseline has a reproducible double-apply/double-charge (0.143 model diff,
  203 vs 107). However a standard staged/copy-on-write commit passes the
  enumerated in-process tests without deep reasoning, and the 10 %/256 KiB/
  process-exit combination is under-specified. If the reviewer treats "static
  reading can produce the correct transaction" as disqualifying, H1 drops to
  不足困难 and this item fails too. I did not do that: the four-owner atomic
  boundary and idempotent retry meet the 困难 floor.
- **Bugfix 2:** Fails. The repair is a one-line 64× scale correction using the
  baseline's own `released_noise_std`; the ledger criterion already passes; the
  "ledger 1.1 with noise 0.1" symptom is not reproducible through the default
  CLI (it needs a separately injected accountant); the 1 % amplitude line is
  statistically unreliable at the default 144-parameter model (6.3 % relative
  standard error for mean |n| on one 144-coordinate step; still ~1.4 % over
  144×20 samples). No non-equivalent H3 route.
- **Diagnosis 1:** Fails. The symptom names the cause; the fix is
  `plan.local_step` → `plan.step` in two call sites. H3 survives via the
  `(epoch,local_step)` trap (it fixes cross-epoch but repeats after resume), but
  H1/H2 are local. The 16 MiB audit cap also contradicts a raw float64 record
  for 1000+200 steps (18.75 MiB) unless "审计记录" means hashes/float32.
- **Migration 1:** The only substantive item. It requires a real v2 format,
  sidecar validation, an ε prior/floor decision, missing momentum semantics,
  sampler replay and atomic rejection across two files. It passes H1/H2/H3 on
  difficulty, but acceptance is not executable as written: only
  `truncated-v1.npz` is shipped (not 3 variants), and "ε≥2.5" cannot distinguish
  the two reasonable ε readings (2.5 vs 1161.606 for the supplied 12-step
  fixture). The "same plan continuous run" is also undefined without sampler
  state and beta.

**Recommended action to the lead:** keep the atomicity and migration items as
research candidates only after tightening their acceptance (process-exit
semantics and 10 % scope for Bugfix 1; the three bad fixtures and ε/plan
semantics for Migration 1); drop or re-scope the noise-amplitude Bugfix and the
noise-key Diagnosis, or replace them with a target that requires a genuine
cross-module invariant. Do not mark any of the four as a qualified item on the
current text.
