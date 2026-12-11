# Independent reader restatement and simplest complete approach

The collector currently conflates the successor of the last transition with the first observation after automatic reset. Preserve the actual successor in immutable transitions, while the actor alone keeps the reset observation and zero hidden state for the next episode. A true termination must ignore the successor value; truncation must bootstrap by processing the actual final observation with the recurrent state after the last action observation. Transport these values unchanged through spawned workers. Keep fragment-local V-trace everywhere else.

Simplest complete approach: change the sampling row to store `nxt` from `Process.step`; retain the existing reset order and random-number consumption. Validate the environment/actor distinction, terminal independence, recurrent bootstrap, exhaustive legal cuts of short episodes, episode identities/action RNG continuation, immutable IPC handoff, full tests, and the specified benchmark. No extra transitions or environment history are needed.

Interpretation: “last-step target” denotes the last transition of the original episode/trajectory, whether it ends at a fragment boundary or is reached after other legal cuts. Equality of every intermediate fragment end against the corresponding interior target in a longer uncut fragment would contradict fragment-local targets (future rewards contribute in the uncut reference). We preserve that documented locality and explicitly test it.


# Implementation and verification

Changed `arl/sampling.py`: transitions store the actual `Process.step` successor (`nxt`). Automatic reset still runs at exactly the original point and only supplies the actor input; the actor resets hidden state/position to zero and increments episode. No learner, target recurrence, IPC format, policy publication, environment, or RNG implementation changes were necessary. README now documents the corrected ownership contract.

The pre-fix regression suite first exposed three intended failures: the real environment successor mismatch, reset-observation-dependent truncation targets, and wrong final-value bootstrap. One initial exhaustive-cut test incorrectly advanced its reference actor between masks; this test bug was corrected before implementing the fix, then the intended three regressions remained. `pre_fix_tests.txt` preserves that corrected pre-fix run.

All 20 unit tests passed (`validation.txt`), including original gradient and deterministic spawned-worker checks plus seven new boundary tests. `compileall` and the actual spawn CLI demo passed. `make` is absent in this container; its exact constituent Python commands were used instead, with no package installation.

Checks cover true termination (vary successor over finite magnitudes up to 1e200), horizon truncation with an independent recurrent bootstrap formula, reset exactly at fragment end, split/unsplit boundary targets, consecutive episodes with zero hidden state, counterfactual prior target changes without modifying later episode identity/actions, exact per-actor environment/action RNG-state equality against an independent step/reset oracle for the full 32-by-16 workload, and immutable transport through two real spawn workers across 16 rounds. Changing reset observations leaves previous truncation targets unchanged. Altering a retained final observation changes the prior truncation target without mutating subsequent actor trajectories.

`verify_cuts.py` independently quantified all legal partitions of the first episode of each actor 0–7 at seed 23 (seven horizon endings, one true termination): **28,674 partitions, maximum absolute final-step target error 0.0**, within 1e-12. The eight episode lengths were 13,13,13,13,13,13,2,13; per-episode partition counts and flags are in `cuts.json`. The guarantee is final-step equality; earlier targets remain the existing fragment-local V-trace recurrence. This is finite exhaustive evidence for the tested episodes, supported by the general invariant that fixed-policy sampling preserves recurrent input state and therefore the final bootstrap across every cut.

# Resource measurement

Fixed seed 23, 32 actors, 16 fragments each, maximum length 8: 512 fragments and 3,065 valid transitions. Inputs were generated before measurement. One update warmup, five timed updates, then one separate tracemalloc update with returned results retained. Interpreter/platform: Python 3.12.16, Linux-7.2.12-orbstack-00394-gbecdd6130068-aarch64-with-glibc2.36.

Five timing samples (seconds): [0.005920819006860256, 0.0061695949989371, 0.006132336013251916, 0.006122623977717012, 0.006169761996716261]. Median: **0.006132336013 seconds**. Independent traced peak: **448768 bytes**, traced current with result retained: 447184 bytes. Scope: update only, excluding prebuilt inputs, interpreter baseline, process startup and IPC. Raw results and final theta are in `benchmark.json`.

The implementation stores **zero additional transitions**, hence 0 <= 3,065. It does not retain environment history, accumulate cross-fragment caches, or keep a transition copy to repair a final row. The existing local `nxt` scalar is written directly into the existing transition field; actor reset state remains separate. Tests deliberately retain bounded reference inputs for comparison; these are not production retention.

No same-semantics speed reference was supplied or established. These are measurements of the repaired implementation, **not a qualification claim or an asserted speed-budget pass**.

# Trace and execution accounting

All filesystem reads, writes, and Python execution occurred through `docker exec adc023-pilot11 ...` in `/work`; no host engineering files, skills, audit materials, reference answers, other containers, additional models, or child agents were accessed. `trace.md` records every execution call including failed attempts. Artifacts remain in `/work`.

At completion there were **10 exec_command invocations**, each via its own functions.exec wrapper, and **2 parent-agent progress message calls**. Thus 12 visible outer tool calls returned; counting both wrappers and nested executions literally gives 22 tool invocations, with no attempt to double-count those toward an execution threshold. No execution calls are excluded: the wrong-root read and missing-make attempt are included. No actual tool-call IDs are exposed to this agent; returned shell chunk IDs are output-chunk identifiers and are not represented as true tool-call IDs. No minimum-call target was pursued.
