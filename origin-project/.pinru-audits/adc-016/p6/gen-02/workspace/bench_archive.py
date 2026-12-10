"""Measure archive ingestion separately from replay retention and row export."""
from dataclasses import asdict
import gzip
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
from tempfile import TemporaryFile
from time import perf_counter
import tracemalloc

from feedback.archive import BLOCK_SIZE, archive_events
from feedback.events import encode
from feedback.replay import Replay
from feedback.workload import generate


MIB = 1 << 20
SAMPLES = 114
LINE_BYTES = 24 << 10


def peak_rss_bytes():
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak if sys.platform == "darwin" else peak * 1024


def fail(issue):
    raise AssertionError(str(issue))


def worker(mode):
    source = sys.stdin.buffer
    wire_bytes = os.fstat(source.fileno()).st_size
    manifest = {"segments": [{"offset": 0, "length": wire_bytes}]}

    def events():
        return archive_events(iter(lambda: source.read(BLOCK_SIZE), b""), manifest, on_issue=fail)

    if mode == "rss":
        baseline = peak_rss_bytes()
        start = perf_counter()
        count = sum(1 for _ in events())
        elapsed = perf_counter() - start
        peak = peak_rss_bytes()
        assert count == SAMPLES * 3, count
        assert peak - baseline < 8 * MIB, (baseline, peak)
        return {"input_rss_baseline_bytes": baseline, "input_rss_peak_bytes": peak,
                "input_rss_increase_bytes": peak - baseline, "input_seconds": elapsed}

    tracemalloc.start()
    assert sum(1 for _ in events()) == SAMPLES * 3
    _, input_peak = tracemalloc.get_traced_memory()
    assert input_peak < 8 * MIB, input_peak
    tracemalloc.stop()

    source.seek(0)
    tracemalloc.start()
    replay = Replay(events())
    retained, build_peak = tracemalloc.get_traced_memory()
    tracemalloc.reset_peak()
    rows = replay.rows(1000)
    assert len(rows) == SAMPLES and all(row.feature and row.label is not None for row in rows)
    exported = sum(len(json.dumps(asdict(row), ensure_ascii=False).encode()) + 1 for row in rows)
    export_current, export_peak = tracemalloc.get_traced_memory()
    return {"input_traced_peak_bytes": input_peak, "replay_retained_traced_bytes": retained,
            "replay_build_traced_peak_bytes": build_peak, "rows": len(rows), "export_bytes": exported,
            "export_additional_retained_traced_bytes": export_current - retained,
            "export_additional_peak_traced_bytes": export_peak - retained}


def main():
    if len(sys.argv) > 1:
        print(json.dumps(worker(sys.argv[1])))
        return
    for level in (6, 0):
        with TemporaryFile() as archive:
            with gzip.GzipFile(fileobj=archive, mode="wb", compresslevel=level, mtime=0) as output:
                for event in generate(SAMPLES):
                    event["payload"] = "x" * (LINE_BYTES - len(encode([event])) - len(b', "payload": ""'))
                    line = encode([event])
                    assert len(line) == LINE_BYTES
                    output.write(line)
            archive.flush()
            result = {"gzip_level": level, "wire_bytes": archive.tell(), "line_bytes": LINE_BYTES,
                      "plain_bytes": SAMPLES * 3 * LINE_BYTES, "events": SAMPLES * 3}
            for mode in ("rss", "trace"):
                archive.seek(0)
                child = subprocess.run([sys.executable, str(Path(__file__).resolve()), mode],
                                       stdin=archive, stdout=subprocess.PIPE, check=True)
                result.update(json.loads(child.stdout))
            print(json.dumps(result))


if __name__ == "__main__":
    main()
