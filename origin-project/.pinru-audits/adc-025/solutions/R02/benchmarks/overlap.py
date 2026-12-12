"""Fixed task workload; trace driver, parser, indexes and full result consumption."""
import gc
import hashlib
import json
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path
import xml.etree.ElementTree as ET
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from xmlstream import Engine

DEPTH = 24
TEXT_BYTES = 256 * 1024
QUERIES = 4
CHUNK = 4096


def chunks():
    yield b'<x>' * DEPTH
    for _ in range(TEXT_BYTES // CHUNK):
        yield b'a' * CHUNK
    yield b'</x>' * DEPTH


def once(mode):
    gc.collect()
    tracemalloc.start()
    started = time.perf_counter()
    count = total = 0
    digest = hashlib.sha256()
    payload_peak = None
    if mode == 'stream':
        e = Engine({str(i): '//x' for i in range(QUERIES)}, handles=True)
        def consume(handles):
            nonlocal count, total
            for handle in handles:
                for part in handle.iter_bytes(CHUNK):
                    digest.update(part)
                    total += len(part)
                count += 1
                handle.release()
        for block in chunks():
            consume(e.feed(block))
        consume(e.finish())
        assert e.document_valid and e.retention.bytes_live == 0
        payload_peak = e.retention.peak_bytes
    else:
        root = ET.fromstring(b''.join(chunks()))
        for node in root.iter('x'):
            for _ in range(QUERIES):
                serialized = ET.tostring(node, encoding='utf-8', short_empty_elements=False)
                digest.update(serialized)
                total += len(serialized)
                count += 1
                del serialized
    elapsed = time.perf_counter() - started
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert count == DEPTH * QUERIES
    return dict(seconds=elapsed, peak_bytes=peak, payload_peak_bytes=payload_peak,
                results=count, read_bytes=total, sha256=digest.hexdigest())


def main():
    raw = {}
    for mode in ('stream', 'tree'):
        once(mode)
        raw[mode] = [once(mode) for _ in range(5)]
    input_bytes = TEXT_BYTES + DEPTH * 7
    bound = input_bytes * 2
    assert len({r['sha256'] for rows in raw.values() for r in rows}) == 1
    assert all(r['payload_peak_bytes'] <= bound for r in raw['stream'])
    assert max(r['peak_bytes'] for r in raw['stream']) <= min(r['peak_bytes'] for r in raw['tree'])
    print(json.dumps(dict(python=sys.version, platform=platform.platform(),
                         protocol='same fixed input; warmup 1, measured 5 per mode; full reads; tracemalloc includes driver and indexes',
                         depth=DEPTH, text_bytes=TEXT_BYTES, queries=QUERIES,
                         input_bytes=input_bytes, largest_result_bytes=input_bytes,
                         payload_bound_bytes=bound, raw=raw,
                         median_seconds={k: statistics.median(r['seconds'] for r in rows) for k, rows in raw.items()}), indent=2))


if __name__ == '__main__':
    main()
