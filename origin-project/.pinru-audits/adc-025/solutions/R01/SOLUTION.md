# Solution

Implemented final-step `[QName='literal']` (either quote style), alongside the existing per-step attribute predicate. Exactly one predicate per step; child predicates are final-step only. No additional XPath syntax. `Engine(queries, bindings)`, `feed(bytes)`, `finish()`, and `Result` remain the public interfaces.

Child names use static query bindings. Any equal direct child's complete parsed descendant text selects the candidate once. Comparisons retain offsets, not text. Compact UTF-8 candidate buffers preserve logical XML (including character-reference CR); the ordered result queue retains only node metadata and accepted payloads. Rejected ancestors do not suppress independently selected descendants. Delivered results have only `subtree_closed` confirmation; only successful `finish()` establishes `document_valid`. Malformed/truncated inputs terminate parsing and clear pending state.

Commands (run from `/work`):

```sh
python3 -m compileall -q xmlstream tests benchmarks
python3 -m unittest discover -s tests -v
python3 benchmarks/predicates.py > benchmarks/predicates-results.json
python3 benchmarks/run.py > benchmarks/baseline-results.json
```

`make` is unavailable in this environment; the equivalent compile/test commands above passed. Makefile targets remain available, including `bench-predicates`.

Validation: **25 tests passed**. Whole-tree oracle checks expanded names, attributes, all text/tails, global node/query order and confirmations. Coverage includes every single byte cut and one-byte feeds for UTF-8, UTF-16 BOM, LE and BE; randomized cuts and whole-input feeds of the full fixed workload; nested candidates, duplicate matching children, empty strings, entities/CDATA, comments/PI, static rebinding/default namespaces, path/attribute composition, rejected ancestors, strict grammar rejection, invalid encoding, truncation/mismatched tags at every cut, errors after matches, terminal failure cleanup, and weak-reference checks that delivered results are not retained. The obsolete baseline assertion rejecting the newly supported syntax now rejects that predicate on a nonfinal step.

Task measurement: **2048 candidates, 512 text bytes each, tail match every third candidate**, alternating namespace rebinding, independent descendant query, and late-deciding matching/rejected root queries. One full-size warmup and five measured rounds per mode. Both modes generate the same input under tracing; the reference builds the full ElementTree and individually serializes each selected subtree. All pending data, input blocks, temporary allocations and returned lists count; consumed results are not archived. The executable benchmark asserts each stream peak is no higher than its corresponding reference peak. Every round delivered 1 ancestor + 683 candidates + 2048 descendants; the rejected root query delivered zero.

| Round | Stream seconds | Stream peak bytes | Tree seconds | Tree peak bytes |
| --- | ---: | ---: | ---: | ---: |
| 1 | 0.465806140 | 4,532,987 | 0.137238745 | 5,798,666 |
| 2 | 0.362695843 | 4,532,627 | 0.137094712 | 5,798,666 |
| 3 | 0.376186999 | 4,532,299 | 0.140696903 | 5,798,666 |
| 4 | 0.360565726 | 4,531,939 | 0.137933326 | 5,798,666 |
| 5 | 0.360056216 | 4,531,611 | 0.138181185 | 5,798,666 |

**All five resource comparisons passed.** Median time: stream 0.362695843s; tree 0.137933326s. Streaming uses less traced peak memory here but is slower. This is a workload measurement, not a universal memory bound; nested retained roots still hold separate payload copies.

Original benchmark also passed (10,000 results per round; original protocol unchanged):

| Round | Stream seconds | Stream peak bytes | Tree seconds | Tree peak bytes |
| --- | ---: | ---: | ---: | ---: |
| 1 | 0.700423248 | 202,328 | 0.036029578 | 9,857,150 |
| 2 | 0.563903626 | 81,312 | 0.034056161 | 9,857,150 |
| 3 | 0.555622019 | 81,480 | 0.033686975 | 9,857,150 |
| 4 | 0.559485944 | 81,408 | 0.033871506 | 9,857,150 |
| 5 | 0.551220377 | 81,336 | 0.035633728 | 9,857,150 |

Original median times: stream 0.559485944s; tree 0.034056161s. The original reference does not serialize results and is not used for the task threshold.

Environment: 3.12.16 (main, Nov 24 2026, 05:07:44) [GCC 12.2.0]; Linux-7.2.12-orbstack-00394-gbecdd6130068-aarch64-with-glibc2.36.

Full raw results and protocol metadata: [task measurements](benchmarks/predicates-results.json), [original measurements](benchmarks/baseline-results.json).
