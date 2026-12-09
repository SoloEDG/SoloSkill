"""Open-arrival request replay with exact output checks and raw timing samples."""
import argparse
import hashlib
import json
import math
import os
import platform
import resource
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

import numpy as np

from engine import execute, make_fixture
from service import ExpertModel, InferenceService, Request


def digest(result):
    return hashlib.sha256(result['assignments'].tobytes() + result['output'].tobytes()).hexdigest()


def make_requests(count, tokens, interval_ms, model):
    requests, expected = [], []
    for i in range(count):
        fixture = make_fixture(tokens, model.weights.shape[1], len(model.weights), 4100 + i,
                               'hot' if i % 4 == 0 else 'balanced')
        capacity = max(1, tokens // 2)
        request = Request.from_fixture('req-%03d' % i, fixture, capacity)
        reference = execute(dict(fixture, weights=model.weights, bias=model.bias,
                                 device_map=model.device_map), capacity, 'serial')
        requests.append(request)
        expected.append(reference)
    return requests, expected


def replay(model, requests, expected, interval_ms):
    futures = []
    with InferenceService(model, max_pending=max(64, len(requests)), mode='grouped') as runner:
        start_ns = time.perf_counter_ns()
        for i, request in enumerate(requests):
            target_ns = start_ns + int(i * interval_ms * 1e6)
            delay = (target_ns - time.perf_counter_ns()) / 1e9
            if delay > 0:
                time.sleep(delay)
            futures.append(runner.submit(request))
        responses = [future.result(timeout=30) for future in futures]
        end_ns = time.perf_counter_ns()
    for response, request, reference in zip(responses, requests, expected):
        if response.request_id != request.request_id:
            raise AssertionError('request identity mismatch')
        np.testing.assert_array_equal(response.result['assignments'], reference['assignments'])
        np.testing.assert_allclose(response.result['output'], reference['output'], rtol=2e-13, atol=2e-13)
    return {'total_ms': (end_ns - start_ns) / 1e6,
            'latencies_ms': [(r.completed_ns - r.submitted_ns) / 1e6 for r in responses],
            'queue_wait_ms': [(r.started_ns - r.submitted_ns) / 1e6 for r in responses],
            'compute_ms': [(r.completed_ns - r.started_ns) / 1e6 for r in responses],
            'request_ids': [r.request_id for r in responses],
            'result_digests': [digest(r.result) for r in responses]}


def percentile(values, fraction):
    ordered = sorted(values)
    return ordered[math.ceil(len(ordered) * fraction) - 1]


def benchmark():
    model_fixture = make_fixture(8, 32, 4, 99)
    model = ExpertModel.from_fixture(model_fixture)
    cases = []
    for name, count, tokens, interval_ms in [('burst', 64, 8, 0.05), ('sparse', 16, 8, 2.0)]:
        requests, expected = make_requests(count, tokens, interval_ms, model)
        replay(model, requests, expected, interval_ms)  # warmup
        raw = [replay(model, requests, expected, interval_ms) for _ in range(5)]
        tracemalloc.start()
        replay(model, requests, expected, interval_ms)
        _, traced_peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        case = {'name': name, 'request_count': count, 'tokens_per_request': tokens,
                'interval_ms': interval_ms,
                'input_sha256': hashlib.sha256(b''.join(r.x.tobytes() + r.scores.tobytes() for r in requests)).hexdigest(),
                'reference_sha256': hashlib.sha256(''.join(digest(r) for r in expected).encode()).hexdigest(),
                'raw_runs': raw,
                'median_total_ms': statistics.median(r['total_ms'] for r in raw),
                'median_p95_latency_ms': statistics.median(percentile(r['latencies_ms'], .95) for r in raw),
                'median_p95_queue_wait_ms': statistics.median(percentile(r['queue_wait_ms'], .95) for r in raw),
                'traced_peak_bytes_separate_run': traced_peak}
        cases.append(case)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform.startswith('linux'):
        rss *= 1024
    root = Path(__file__).parent
    return {'schema_version': 1, 'environment': {'platform': platform.platform(),
            'python': sys.version.split()[0], 'numpy': np.__version__,
            'thread_limits': {k: os.environ.get(k) for k in
                              ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS')}},
            'source_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
                              (root / 'engine.py', root / 'service.py', root / 'service_benchmark.py')},
            'measurement_scope': 'Single CPU worker; fixtures and independent references allocated before timing; response includes real routing, expert arithmetic and scatter. RSS is whole-process high-water, not per case. Tracemalloc run is separate from timing. Logical dispatch does not imply network.',
            'warmup_runs': 1, 'measured_runs': 5, 'process_peak_rss_bytes': rss,
            'cases': cases}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    report = benchmark()
    body = json.dumps(report, indent=2, allow_nan=False) + '\n'
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(body)
    print(body)
