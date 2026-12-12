# Independent pilot report

Result: partial implementation, task acceptance NOT achieved. No P6 pass claim.

## Independent reading and approach

`reader.md` was written before implementation, containing my independent restatement and simplest complete proposed approach. Only adc024-pilot1 /work files were read or changed. No host source, skills, audit files, other containers, reference solution, package installation, or network access was used. No agents were delegated.

## Implemented

Distinct storage accounting traverses validity/data backing allocations, recursive children, immutable dictionary versions and Concat dependencies. It deduplicates by backing-object identity. Roots include current dictionaries, active Batches, independent held Array leases, pending framing input, metadata and processing body. Framing transfers its accumulated bytearray instead of copying it into bytes.

Explicit business operations: `column.hold()`, `child.hold()` and `lease.release()` / `decoder.release(lease)`. A held child or column survives parent Batch release. Borrowed views are invalidated, and revocation clears their underlying array references so revoked views cannot silently retain uncharged payload. Shared storage is retained once until its last dependency disappears. Dictionary replacement/delta keep old consumers bound to immutable versions. Release permits pending work to resume with unchanged caller suffix. Compression is explicitly refused, with native decompression temporary allocation zero.

Stage admission reserves remaining stage length before accepting bytes. Insufficient consumer-releasable space returns the exact consumed input prefix; irreducible stages raise BudgetError. Atomic record validation remains before publication. Errors are fail-stop.

## Verification

Final actual run: `python3 -m unittest discover -s tests -v`: 12 tests passed, 1.965 seconds. Tests compare real nested/replacement/delta IPC with frozen JSON and exercise whole input, byte-by-byte, every single cut, deterministic random chunks (20 per stream in added suite plus existing random test), null/value equality, retained child/column lifetime, duplicate release, budget pause and suffix resend, old dictionary bindings, impossible stage, sticky errors, malformed dictionary-index atomicity, compression refusal, truncation and EOS.

Additional cut/random tests use a 2048 B budget, not the required 1x/2x budgets. The lifecycle test uses 650 B and demonstrates zero-consumption pause while a held child remains, then resumes after its release. This is evidence for behavior only, not acceptance of the exact-budget target.

## Actual 1x/2x results

Reference is distinct backing storage with all decoded arrays and current dictionaries held from a successful generous-budget whole-stream decode. `measurements.json` contains raw results.

| Stream | Reference B | Generous-budget peak | 1x | 2x |
|---|---:|---:|---|---|
| nested | 368 | 792 | budget368, peak4, deterministic error | budget736, peak608, paused at consumed1464 |
| replacement | 96 | 240 | budget96, peak4, deterministic error | budget192, peak192, paused at consumed528 |
| delta | 88 | 240 | budget88, peak4, deterministic error | budget176, peak168, deterministic error |

Each measured peak is within its configured cap; NONE of those six probes completed with all arrays retained. The all-goal acceptance criterion therefore fails. These are actual probes, not extrapolations.

The simplest full-metadata accumulator cannot pass 1x: nested schema metadata408 exceeds array-storage368; replacement schema144 exceeds96; delta schema144 exceeds88. Replacement dictionary metadata168 and delta metadata176 add further pressure. This is a limitation of this implementation, not a proof that incremental metadata interpretation is impossible. Full acceptance likely needs an incremental metadata representation or clarification of whether schema/metadata are excluded from the specified payload definition.

## Benchmark

README-equivalent nested workload, 100 streams, decode plus to_pydict, output retained: warmup1 and five actual rounds (seconds): 0.0271877570, 0.0284757180, 0.0279752490, 0.0277121410, 0.0282903550. Median: 0.0279752490 s.

A separate fresh process measures: decoder payload peak792 B, Python tracemalloc peak661401 B, Linux RSS process high-water16572416 B; 200 materialized Batches retained in Python output. RSS includes interpreter and prebuilt input, whereas payload excludes caller input not yet submitted and materialized Python consumer results. Tracemalloc excludes prebuilt input and does not replace either payload or RSS. Native decompression temporary storage0 B because compressed inputs are refused before calling LZ4. No before/after ratio claimed because a preserved untouched baseline benchmark was not measured.

## Incomplete items / limits

- Exact 1x/2x completion target fails as shown above.
- Metadata is accumulated in full, with stage-level rather than incremental metadata admission.
- Replacement admission conservatively keeps the current dictionary until successful install; this may reject a budget that a carefully staged replacement could accept.
- Raw backing payload lengths are counted; allocator slack/capacity and parsed schema Python objects are not included in that byte metric. RSS reports actual process memory separately. No universal RSS cap claimed.
- Cut/random equivalence under the exact failing budgets cannot be claimed.
- No native decompression expansion work was attempted; explicit rejection is allowed by task.

## Tool trace and P6

Ten actual exec_command invocations, each wrapped by functions.exec and each command exclusively `docker exec adc024-pilot1 ...`. Nine returned chunk IDs are preserved in trace.md. The final invocation cannot know its own eventual returned chunk ID inside its process; parent receives it. There is no separate real tool-call ID exposed to this runner, so none is invented.

Effective returned work calls: 10 at final return. Even excluding trace/report-only final call leaves9; neither count approaches50. Calls1-4 establish task/code/size evidence; call5 implements and surfaces expected obsolete compression-test failures; call6 repairs reference revocation and verifies11 tests; call7 attempts actual measurements and fails within an otherwise exit0 shell; call8 fixes pause interpretation and produces measurements plus passing tests; call9 adds atomicity evidence and reruns12 tests; call10 writes final report. No duplicate polling, filler, or deliberate call splitting was used. The failed benchmark is not counted as successful verification. No P6 conclusion beyond observed call count and incomplete acceptance is justified.
