# Solution

Shared 16KiB body blocks replace per-selected-ancestor serialization. A selected root stores a namespace-completed opening tag and a bounded range of shared blocks. Four query identities matching one node share the same payload. Only root ranges and block references are duplicated; body bytes are not. Dead blocks are reclaimed when their last selection, handle or reader lease disappears (partially used block edges remain until that block is free).

## Interfaces

- `Engine(queries, bindings=None, handles=True)` returns document-ordered `ResultHandle` lists from `feed(bytes)` and `finish()`. Default text results and CLI remain compatible.
- `handle.iter_bytes(chunk_size=16384)` starts an independent UTF-8 byte stream and acquires its lease immediately. Repeated calls reread the complete result. Release other handles, release this handle, continue feeding, or encounter a later XML error without changing an existing reader. Exhaust or `close()` iterators to release their leases.
- `handle.release()` is idempotent; new reads then fail. Handles support context management and reclamation on abandonment. `handle.xml` explicitly materializes only that result.
- `engine.cancel_query(identity)` discards that query’s undelivered selections, stops future matches and returns newly unblocked results. Delivered handles remain valid. `engine.close()` abandons input and pending ownership.
- Namespace completion, name/attribute matching and the documented query subset remain intact. No XPath features added. Character-reference CR is escaped on output to preserve its logical value.
- `confirmation` remains `subtree_closed`, including after successful finish. Only successful `finish()` plus `engine.document_valid` confirms the document. Failed calls discard undelivered results and terminate input; previously delivered readers remain stable.

## Commands and validation

```sh
python3 -m compileall -q xmlstream tests benchmarks
python3 -m unittest discover -s tests -v
python3 benchmarks/overlap.py > benchmarks/overlap-results.json
python3 benchmarks/run.py > benchmarks/normal-results.json
```

Compilation succeeded; all 24 tests passed (14 original, 10 added). Tests cover every two-part byte cut and byte-at-a-time UTF-8 / UTF-16 (BOM and declared byte orders), empty feeds, namespaces and attribute normalization, entities/CDATA/CR, overlapping rereads, outside-in/inside-out/interleaved releases, reader leases acquired before first read, subsequent appends, cancellation/unblocking, progress reclamation, abandoned handles, truncation, malformed XML at every cut, terminal errors and rejection of DTD/external resources. The full 256KiB text also passes byte-at-a-time feeding with bounded block count. `make` is unavailable in this container, so its compile/test commands were run directly; `make bench` now includes both benchmarks.

## Fixed task measurement

The workload is unchanged: 24 nested selected `x` elements, 256KiB innermost text, four identical `//x` expressions with distinct identities. One warmup and five measured runs per implementation. Input is generated during tracing in 4096-byte text batches; tracing begins before engine/tree construction and includes the driver’s input, indexes, interpreter allocations, all parsing and complete consumption. The reference builds a complete ElementTree and serializes every selected result individually for each identity. Neither side saves result history. SHA-256 covers every result byte in document/query order.

Input and largest result: **262,312 bytes** each. Required payload bound: **524,624 bytes**. Actual retained XML peak: **262,381 bytes** in all five runs; retained XML after consumption: **0**. Accounting includes delivered handles/readers and root prefixes, counting each body block once. Tracemalloc additionally counts object/index overhead and bytearray spare capacity.

Each run read **96 results / 25,174,224 bytes**. Both implementations, all runs: `0be4785ac3558f322b979ef7770ca78636d631d8f766841fe7a405e53dd0dc66`.

| Run | Stream peak bytes | Tree peak bytes | Stream seconds | Tree seconds |
| --- | ---: | ---: | ---: | ---: |
| 1 | 362445 | 1063935 | 0.039619271 | 0.023137177 |
| 2 | 361821 | 1063935 | 0.039336872 | 0.022705662 |
| 3 | 361501 | 1063935 | 0.039447447 | 0.022936481 |
| 4 | 361149 | 1063935 | 0.074681826 | 0.022991020 |
| 5 | 360829 | 1063935 | 0.039285125 | 0.022879734 |

Median seconds: stream **0.039447447**, tree **0.022936481**. Every stream peak is below every reference peak (the executable benchmark asserts this, as well as the unchanged payload bound and matching hashes). The stream uses less peak memory but is slower on this workload.

## Existing benchmark

Original workload/protocol retained: warmup 1,000 items, five measured 10,000-item runs. This benchmark compares the original text-result path with full-tree parsing/counting; it is separate from the task’s full-serialization reference above. All runs counted 10,000 results.

| Run | Stream peak bytes | Tree peak bytes | Stream seconds | Tree seconds |
| --- | ---: | ---: | ---: | ---: |
| 1 | 104592 | 9857150 | 0.713658920 | 0.035167466 |
| 2 | 81632 | 9857150 | 0.692700648 | 0.032212275 |
| 3 | 81112 | 9857150 | 0.693807579 | 0.033241878 |
| 4 | 81048 | 9857150 | 0.674578324 | 0.032200860 |
| 5 | 81376 | 9857150 | 0.678179016 | 0.031550442 |

Median seconds: stream **0.692700648**, tree **0.032212275**.

Environment: 3.12.16 (main, Nov 24 2026, 05:07:44) [GCC 12.2.0]; Linux-7.2.12-orbstack-00394-gbecdd6130068-aarch64-with-glibc2.36. Full precision results and protocol metadata are saved in `benchmarks/overlap-results.json` and `benchmarks/normal-results.json`. No thresholds were relaxed; no RSS substitution or disk spill was used.
