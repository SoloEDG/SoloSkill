# Solution

Implemented bounded, occurrence-level training as the default `Trainer` path. Workers encode their own shards in 16-row tiles, exchange global embeddings, compute owned derivatives against every global anchor, and recompute their local activations for backward. Row/column softmax tiles retain all negatives. Bias accumulators preserve occurrence-order summation across shards; padded computation rows never enter the objective. The existing normalization derivative, trainable log temperature, immutable State, and single Adam update per logical batch are preserved.

`Trainer(world=3, block_rows=16).step(state, pairs, counts)` returns the new State and a report with loss, every parameter gradient, `scale_gradient`, worker PIDs and traced peaks. `crash_rank` and `crash_phase="after_backward"` inject a late failure. The parent only coordinates, reduces parameter gradients and commits Adam; it does not encode or backpropagate input rows. Larger tile sizes or different workloads are not promised the task’s fixed resource bound.

Commands (run from `/work`; `make` is unavailable here, so its commands were run directly):

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python3 -m compileall -q contrastive tests benchmarks
python3 -m unittest discover -s tests -v
python3 benchmarks/bounded.py
python3 benchmarks/run.py
python3 -m contrastive --pairs 17 --workers 3 --batch 11 --steps 2
```

Results: all 18 normal/unit tests passed; the original benchmark passed all 10 rounds; the demo passed all four updates. Task acceptance passed all eight cases below, with 1 warmup + 5 measured rounds per case, followed by three consecutive updates compared with independent full-batch reference states. Data and model seed: 122; 1024 pairs, input widths 8/6, hidden width 1024, embedding width 16. Saturated cases multiply both first-layer weight matrices by 40. Both all-zero-side cases retain every occurrence.

Python 3.12.16, NumPy 2.0.2; single-thread numerical backend. The 128-pair full reference measured **5,548,664 bytes in each of five rounds** after warmup. The task’s threshold remains **5,548,984 bytes**. Parent tracing covers the entire step, including validation, input/model serialization, exchanged buffers, pending gradients and all new Adam state. Each worker traces from receipt of its existing raw inputs/model through gradient serialization/send, including input-array conversion, encoding, comparison, recomputation and backward. No caches or work buffers are preallocated outside tracing; process startup alone is excluded. These are Python + NumPy allocation peaks, not RSS.

| Case / counts | Parent max bytes | Rank 0 / 1 / 2 max bytes | Median seconds |
|---|---:|---|---:|
| random_1_0_1023 | 4,767,688 | 1,306,619 / 1,305,034 / 1,682,353 | 0.182863 |
| random_341_342_341 | 1,970,962 | 1,431,379 / 1,431,556 / 1,431,377 | 0.151672 |
| zero_left_1_0_1023 | 3,686,001 | 1,306,525 / 1,304,974 / 1,682,210 | 0.142170 |
| zero_left_341_342_341 | 1,945,699 | 1,431,425 / 1,431,699 / 1,431,425 | 0.100680 |
| zero_right_1_0_1023 | 3,953,609 | 1,306,035 / 1,304,839 / 1,682,401 | 0.153450 |
| zero_right_341_342_341 | 1,959,223 | 1,431,283 / 1,431,646 / 1,431,232 | 0.113119 |
| saturated_1_0_1023 | 4,769,868 | 1,306,068 / 1,304,988 / 1,682,309 | 0.186660 |
| saturated_341_342_341 | 1,975,063 | 1,431,379 / 1,431,605 / 1,431,326 | 0.153063 |

Maximum absolute differences across all three steps of all eight cases (asserted with `rtol=0` equivalent absolute checks, fixed limit **1e-11**):

| Quantity | Max absolute difference |
|---|---:|
| params | 2.308483265656136e-15 |
| m | 3.5527136788005009e-15 |
| v | 1.7347234759768071e-18 |
| gradients | 1.7763568394002505e-15 |
| loss | 1.0658141036401503e-14 |
| scale_gradient | 6.6613381477509392e-16 |
| log_scale | 0 |
| scale_m | 6.9388939039072284e-17 |
| scale_v | 6.5052130349130266e-19 |

Each case also passed worker termination after backward (after earlier ranks had returned gradients), unchanged input-state fingerprint, and recovery on the same input. An invalid optimizer candidate after all workers completed was rejected without mutation; retry succeeded. Unit tests additionally cover startup failure, empty shards/batches, remote keys, tile tails, the nonzero normalization derivative at zero output, and a parent-encoding trap proving that real spawned workers perform encoding.

Full retained results:

- `benchmarks/results/bounded_results.json`: all 40 raw measurement rounds with each PID and per-process peak, five reference rounds, all 24 per-step losses/temperature gradients and error summaries.
- `benchmarks/results/bounded_arrays.npz`: complete actual and reference parameter gradients, parameters, Adam first/second moments, loss and scalar temperature state for every case and step. Example key: `random_1_0_1023/step3/actual/m/left_w1`; load using `numpy.load`. No arrays are sampled or truncated.
- `benchmarks/results/normal_benchmark.json` and `demo.json`: original benchmark and CLI results.

The independent full-batch objective and reference execution remain intact. The optional bias accumulator in `pullback` leaves its reference/default summation unchanged. The memory tradeoff is recomputation and serialized bias accumulation, with O(N × embedding width) retained global embeddings and O(tile rows × N) comparison scratch.
