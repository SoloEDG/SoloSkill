# Solution

Implemented separate `contrastive.entities.EntityTrainer` and `entity_reference`; existing occurrence APIs and CLI retain their behavior.

Interface: `EntityTrainer(world, timeout).step(state, pairs, counts=None, crash_rank=None, owners=None)` returns a new State and report containing total/directional losses, all tower gradients, log-temperature gradient, actual worker PIDs, encoded IDs, and allocation peaks. `counts` partitions records; `owners={"left": {id: rank}, "right": {id: rank}}` explicitly assigns each encoder owner. Without owners, the first shard containing the entity owns it. See README.md for complete details.

Canonical side-specific entities and deduplicated positive edges produce rectangular global candidate sets. Each positive is weighted by inverse anchor degree, each anchor by inverse directional entity count, and each direction by one half. Thirty-two-anchor score blocks bound scratch memory. Only worker processes encode/backpropagate; globally summed feature derivatives return to each explicit owner. Conflict validation precedes dispatch; immutable Adam commit preserves parameters, moments and step on rejection. Worker failure closes the process group and retry starts fresh workers.

Commands (run from /work):

```sh
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m unittest discover -s tests -v
python3 -m compileall -q contrastive tests benchmarks
python3 benchmarks/entities.py > benchmarks/entity_results.json
```

Validation: all 20 tests passed (14 unchanged baseline tests, 6 entity tests); compilation passed. `make` is unavailable in this container, so its check commands were executed directly. Entity tests cover three consecutive Adam updates against an independent dense objective, all parameter/temperature finite differences (absolute tolerance 2e-8), feature finite differences, rectangular candidates, unequal degrees, replay/order invariance, cross-shard duplicate identities, uneven/empty shards, empty tower owners, explicit ownership, parent encoding/backpropagation prohibition, complete-state conflict atomicity and corrected retry, worker crash/restart, empty batches, and invalid ownership/scheduling.

Public measurement: seed 121; 512 images, 768 texts, 1536 input associations; hidden 32, embedding 16; three spawned workers, single-thread numerical backends; one warmup followed by five consecutive Adam updates. All Python/NumPy allocations are traced: parent before entry through complete output/state; workers after receiving original inputs/model through exchange, gradient output serialization and completed parent commit. Original input/model allocations are excluded as specified. No exchange buffers or pending outputs are excluded.

Fixed acceptance limits remain **25,680,464 bytes per process** and **1e-11 maximum absolute error**. Errors below cover both directional losses, total loss, every parameter gradient, scale gradient, all parameters, both Adam moments, scale/moments and step, against a separately evolving dense-reference state.

| Round / Adam step | Parent peak B | Worker peaks B (rank 0 / 1 / 2) | Dense reference peak B | Max absolute error | Distributed / reference seconds |
|---|---:|---|---:|---:|---|
| 0 / 2 | 1,466,687 | 1,495,694 / 1,495,699 / 1,495,302 | 25,987,368 | 3.552713678800501e-15 | 0.080957 / 0.062755 |
| 1 / 3 | 1,467,912 | 1,495,554 / 1,495,694 / 1,495,256 | 25,986,479 | 1.77635683940025e-15 | 0.079532 / 0.060135 |
| 2 / 4 | 1,471,288 | 1,495,694 / 1,495,655 / 1,495,355 | 25,992,015 | 3.552713678800501e-15 | 0.087978 / 0.059900 |
| 3 / 5 | 1,468,161 | 1,495,701 / 1,495,694 / 1,495,309 | 25,986,625 | 8.881784197001252e-16 | 0.078787 / 0.060319 |
| 4 / 6 | 1,474,322 | 1,495,469 / 1,495,602 / 1,495,166 | 25,987,212 | 8.881784197001252e-16 | 0.082364 / 0.061686 |

Maximum parent peak: 1,474,322 B; maximum worker peak: 1,495,701 B. Maximum absolute error: 3.552713678800501e-15. Median distributed/reference time: 0.080957 / 0.060319 seconds. All five rounds pass both fixed thresholds.

The independent dense implementation measured up to 25,992,015 B locally; this is reported separately and does not replace or relax the task's fixed 25,680,464-byte envelope. Measurements are traced allocation peaks, not RSS or GPU memory.

Environment: Python 3.12.16, NumPy 2.0.2, Linux-7.2.12-orbstack-00394-gbecdd6130068-aarch64-with-glibc2.36. Actual worker PIDs: [354, 355, 356]; each round encoded left/right counts 171/256, 171/256, 170/256 on ranks 0/1/2. Full raw results, directional losses, timings, PIDs, encoding counts, and wire bytes are preserved in `benchmarks/entity_results.json`. No task thresholds or baseline benchmark files were changed.
