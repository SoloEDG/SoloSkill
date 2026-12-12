# Focused final review

The independent [BLIND_REVIEW.md](BLIND_REVIEW.md) remains unchanged. SHA-256 before and after this follow-up: `8f8ebc14f7277384a4958303447f34b42a942ec0b47f1bcaff18b4f06a6c3c42`. Both submitted `SOLUTION.md` files were inspected only after that review was saved. No source was repaired and nothing was merged into the baseline. This follow-up carries forward the design verdicts rather than redoing them.

## Independent call accounting

Counted only each supplied solve trace's `response_item` outer `custom_tool_call`/`function_call` records, deduplicated by `call_id` and matched to a returned output with the same ID. All recorded calls are completed outer `exec` calls. Nested commands, shell statements, separate tool-output blocks, test rounds, polling operations within an exec, and event-log copies are not extra calls. These traces each contain the implementation request for their own TASK.md; current reviewer calls and any task-author/review activity outside those solve traces are excluded. Required SOLUTION.md generation is a solve deliverable, not a separate author audit.

| Solve | Unique completed pairs | Pure polling/configuration excluded | Substantive outer calls, including mixed calls once | Mixed calls | If every mixed call were excluded wholesale |
|---|---:|---:|---:|---:|---:|
| R01 | 13 | 0 | **13** | 4 | 9 |
| R02 | 10 | 0 | **10** | 1 | 9 |

There are no unpaired calls, orphan returns or duplicate call IDs in either trace. No pure polling/configuration outer call appears. File/task discovery is substantive inspection, not configuration. Failed `rg`/`make` commands do not create extra calls or erase other completed work in their enclosing exec.

**Mixed-call uncertainty:** the five marked calls combine empty `write_stdin` polling with independent substantive work. I count each enclosing exec once for that work and give the polling no separate credit. A policy excluding an entire mixed call would yield the last column. Even the unfiltered outer-pair ceilings, 13 and 10, cannot meet 50. Counts are never combined across tasks.

### R01 IDs

Trace: `trace-R01/2026/12/12/rollout-2026-12-12T01-02-56-01a267c6-4442-7f71-9a06-c1dd7c362603.jsonl`.

| Call ID | Call/return JSONL lines | Work/classification |
|---|---|---|
| `call_d9739c6d3d1f43a9b0fd3bcfbb95b22e` | 13 / 17 | Read task; attempted file discovery (rg unavailable). |
| `call_561d5776b9144364895d725db086e9ac` | 19 / 22 | Discover project files. |
| `call_ade302084db149feaac057bfee5dccb6` | 24 / 28 | Read source, README, tests and benchmark. |
| `call_5c35e64d44b44f0aa3731d5198e923a4` | 34 / 37 | Write implementation/test changes; attempt make check. |
| `call_78f5937c923941f0a229ea6381613434` | 41 / 44 | Run checks; write and launch acceptance benchmark. |
| `call_43a4e1e69cd141cc938f5c49a52d3eb2` | 49 / 52 | MIXED: write/run predicate tests plus poll benchmark. |
| `call_4c9a94b6ee274dd9b6bb85a1b622a6ad` | 58 / 61 | Read benchmark results and retention/results source. |
| `call_57c38e6fd5ed4e2bb63c0d0ad0b699aa` | 65 / 67 | Edit result queue/tests; run benchmark and tests. |
| `call_efed9551feb74c0ab7b01a0b1ede6cf8` | 72 / 75 | MIXED: poll prior execution plus read benchmark JSON. |
| `call_caa61c5aaf2a422abaf7e69a33ee62c9` | 79 / 81 | Fix CR serialization; extend tests/docs; run checks and benchmarks. |
| `call_d309ba88ee894ad0a5fbe455811f2d4b` | 88 / 91 | MIXED: poll prior execution plus inspect source/docs/benchmark results. |
| `call_1cbe8080c8994bca8f0d95a99834bbbc` | 95 / 97 | Edit implementation/tests; rerun checks and benchmarks. |
| `call_dda95ad54ea54314801e8cee44e98b80` | 102 / 105 | MIXED: poll prior execution plus generate required SOLUTION.md from measurements. |

### R02 IDs

Trace: `trace-R02/2026/12/12/rollout-2026-12-12T01-02-56-01a267c6-45bd-7131-9a06-f09cbe7c1ae5.jsonl`.

| Call ID | Call/return JSONL lines | Work/classification |
|---|---|---|
| `call_72dc317e1ebf4a57b149f51bfc03d01d` | 13 / 17 | Read task; attempted file discovery (rg unavailable). |
| `call_71705ea8018341a488dc73b751e37d23` | 19 / 22 | Discover project files. |
| `call_5e5f2a419c3844af8a96846d998869b2` | 24 / 28 | Read source, README, tests and benchmark. |
| `call_829c2014daac4986b370ac8d4b3b8b6b` | 34 / 37 | Write shared-storage implementation; attempt make check. |
| `call_13e4f1301a6b453eba759265cd2ead63` | 41 / 44 | Run tests and compilation. |
| `call_0f6f910950b7403e9d4a5e813987a8f1` | 48 / 51 | Write handle tests and acceptance benchmark; run tests. |
| `call_e1e3c4e2dbad4f0f8550b627aae3f9b9` | 57 / 61 | Fix encoding fixture; run tests and launch acceptance benchmark. |
| `call_44a56b73cb8f45c2bdc35f2ea216027e` | 65 / 68 | Read benchmark/source/diff; launch original benchmark. |
| `call_ff26235c52954a959c12415e810cf54b` | 73 / 76 | MIXED: edit failure cleanup/tests/docs; run checks and acceptance benchmark; poll original benchmark. |
| `call_db37225f9f9045e1920bb203603fe8b9` | 82 / 85 | Rename result artifact and generate required SOLUTION.md from measurements. |

## Independently rerun acceptance

From each submission directory, ran the supplied compile/test recipe once, then its task benchmark once. Each benchmark invocation itself performs the prescribed one warmup and five measured rounds per mode. `make` is unavailable, so its commands were used directly. The unrelated original benchmark was not rerun.

```sh
# In each submission:
python3 -m compileall -q xmlstream tests benchmarks
python3 -m unittest discover -s tests -v
# In submitted-R01:
python3 benchmarks/predicates.py
# In submitted-R02:
python3 benchmarks/overlap.py
```

All commands exited successfully. R01: **25/25 tests passed**. R02: **24/24 tests passed**. Environment: Python 3.12.16, Linux aarch64. Independent test/benchmark outputs are `/tmp/final-review-R01-tests.txt`, `/tmp/final-review-R02-tests.txt`, `/tmp/final-review-R01-bench.json`, and `/tmp/final-review-R02-bench.json`; submitted result artifacts were not overwritten. Test runs for the two submissions were launched independently in parallel; times are local observations, not isolated performance claims.

| Measured round | R01 stream peak | R01 tree peak | R02 stream peak | R02 tree peak |
|---|---:|---:|---:|---:|
| 1 | 4,532,987 | 5,798,666 | 362,445 | 1,063,935 |
| 2 | 4,532,627 | 5,798,666 | 361,821 | 1,063,754 |
| 3 | 4,532,299 | 5,798,666 | 361,501 | 1,063,935 |
| 4 | 4,531,939 | 5,798,666 | 361,149 | 1,063,935 |
| 5 | 4,531,611 | 5,798,666 | 360,829 | 1,063,935 |

All peaks are traced bytes, not RSS. **Both supplied acceptance benchmarks pass their executable resource assertions.**

- **R01:** 2,048 candidates with 512 text bytes each, namespace rebinding, descendant query and late root predicates. Every round returns 1 accepted ancestor, 0 rejected-root results, 683 candidates and 2,048 descendants. All five stream peaks are below their paired tree peaks. Median seconds: stream **0.364196414**, tree **0.132817304**. The benchmark compares counts and memory; logical-content/order checks are in the supplied tests, not an exhaustive benchmark oracle.
- **R02:** 24 levels, 256 KiB text, four query identities; every round reads **96 results / 25,174,224 bytes**. Retained-payload peak is **262,381 bytes** in every stream round, below **524,624 bytes**; the benchmark also asserts zero retained payload after consumption. Maximum stream traced peak is below minimum reference peak. Every stream/tree round has SHA-256 `0be4785ac3558f322b979ef7770ca78636d631d8f766841fe7a405e53dd0dc66`. Median seconds: stream **0.038410610**, tree **0.022591947**.

These are passes for the supplied concrete fixtures and read schedules. Both references build full ElementTree from a joined generated input and serialize individual results; the join is inside tracing. R01 uses Unicode serialization; R02 uses UTF-8. No reference or threshold was modified. These measurements resolve the supplied benchmark outcome, not every ambiguity in the original drafts or universal conformance.

## Only the two requested defect rechecks

**CR round-trip: fixed in both submissions for the original counterexample.** Input `<r><x>A&#13;B</x></r>` now produces `<x>A&#13;B</x>`. Parsing the extracted subtree preserves `A\rB`, matching the original tree. This passed in R01's text API and R02's text and streamed-handle APIs.

**Invalid QName: persists in both submissions.** Input `<r xmlns:p="u"><p:1/></r>` is accepted using `//*`; successful `finish()` sets `document_valid == True`. Both emit expanded name `('u', '1')` and subtree `<p:1 xmlns:p="u"></p:1>`. ElementTree rejects that extracted result as an invalid token. R02 exhibits this in both text and handle modes. Thus successful tests/resource assertions must **not** be described as complete XML/namespace correctness: both retain the inherited invalid-QName acceptance and non-parseable-result defect. No other custom probes or repairs were performed.

## Carried-forward verdicts and collection outcome

| Task | H1 | H2 | H3 | >=50 genuine calls per solve | Collection outcome |
|---|---|---|---|---|---|
| R01 | below-difficult | below-difficult | below-difficult | **No: 13**, including mixed calls once | **Does not qualify** |
| R02 | below-difficult | difficult | below-difficult | **No: 10**, including mixed calls once | **Does not qualify** |

These H1/H2/H3 verdicts are unchanged from the saved blind review. The collection requires **all three dimensions difficult AND at least 50 genuine calls in each full solve**. Neither task satisfies either conjunction as a whole. Tool-count qualification is now **not met**, rather than pending. Implementation status is **supplied tests and acceptance benchmark pass, qualified by a reproduced namespace correctness failure** for both submissions. Passing implementations or author-selected architectures do not retroactively establish the blind difficulty claims.
