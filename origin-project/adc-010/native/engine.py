"""CPU MoE top-1 reference. Device ids model placement, not distributed execution."""
import os
for _key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'):
    os.environ.setdefault(_key, '1')
import argparse
import hashlib
import json
import math
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path
import numpy as np


def make_fixture(count=1024, width=32, experts=4, seed=20261209, distribution='balanced'):
    if count < 0 or width < 1 or experts < 1 or distribution not in ('balanced', 'hot'):
        raise ValueError('invalid fixture dimensions or distribution')
    rng = np.random.default_rng(seed)
    scores = rng.random((count, experts))
    if distribution == 'hot':
        scores[:, 0] += 2
    return {'ids': ['batch0:t%d' % i for i in range(count)],
            'samples': ['batch0:s%d' % (i // 3) for i in range(count)],
            'x': rng.uniform(-1, 1, (count, width)), 'scores': scores,
            'weights': rng.uniform(-1 / math.sqrt(width), 1 / math.sqrt(width), (experts, width, width)),
            'bias': rng.uniform(-0.1, 0.1, (experts, width)),
            'source_devices': np.zeros(count, dtype=np.int64),
            'device_map': np.arange(experts, dtype=np.int64) % 2}


def route(scores, capacity):
    if isinstance(capacity, bool) or not isinstance(capacity, (int, np.integer)) or capacity < 0:
        raise ValueError('capacity must be a nonnegative integer')
    if scores.ndim != 2 or scores.shape[1] < 1 or not np.isfinite(scores).all():
        raise ValueError('scores must be finite with at least one expert')
    loads = np.zeros(scores.shape[1], dtype=np.int64)
    assignments = np.full(scores.shape[0], -1, dtype=np.int64)
    for i, expert in enumerate(np.argmax(scores, axis=1)):
        if loads[expert] < capacity:
            assignments[i] = expert
            loads[expert] += 1
    return assignments


def validate(f):
    x, weights, scores, bias = (f[k] for k in ('x', 'weights', 'scores', 'bias'))
    if any(not isinstance(a, np.ndarray) or a.dtype != np.float64 for a in (x, weights, scores, bias)):
        raise ValueError('x, weights, scores and bias must be float64 arrays')
    if x.ndim != 2 or weights.ndim != 3 or scores.ndim != 2:
        raise ValueError('invalid tensor rank')
    n, d = x.shape
    e = scores.shape[1]
    if d < 1 or e < 1 or scores.shape[0] != n or weights.shape != (e, d, d) or bias.shape != (e, d):
        raise ValueError('incompatible tensor shapes')
    if len(f['ids']) != n or len(set(f['ids'])) != n or len(f['samples']) != n:
        raise ValueError('ids must be unique and match tensor rows')
    if any(not np.isfinite(a).all() for a in (x, weights, scores, bias)):
        raise ValueError('nonfinite tensor input')
    for name, size in (('source_devices', n), ('device_map', e)):
        a = f[name]
        if a.shape != (size,) or not np.issubdtype(a.dtype, np.integer) or np.any(a < 0) or np.any(a > 1023):
            raise ValueError('invalid device mapping')


def execute(f, capacity, mode='serial'):
    validate(f)
    if mode not in ('serial', 'grouped'):
        raise ValueError('unknown execution mode')
    assignment = route(f['scores'], capacity)
    output = np.zeros_like(f['x'], dtype=np.float64)
    if mode == 'serial':
        for i, e in enumerate(assignment):
            if e >= 0:
                affine = np.einsum('i,ij->j', f['x'][i], f['weights'][e], optimize=False) + f['bias'][e]
                if not np.isfinite(affine).all():
                    raise FloatingPointError('expert affine result exceeded finite float64 range')
                output[i] = np.tanh(affine)
    else:
        for e in range(len(f['weights'])):
            rows = np.flatnonzero(assignment == e)
            if len(rows):
                affine = np.einsum('ni,ij->nj', f['x'][rows], f['weights'][e], optimize=False) + f['bias'][e]
                if not np.isfinite(affine).all():
                    raise FloatingPointError('expert affine result exceeded finite float64 range')
                output[rows] = np.tanh(affine)
    devices = max(int(f['device_map'].max()), int(f['source_devices'].max()) if len(assignment) else 0) + 1
    dispatch = [0] * devices
    for i, e in enumerate(assignment):
        if e >= 0 and f['source_devices'][i] != f['device_map'][e]:
            dispatch[int(f['device_map'][e])] += f['x'].shape[1] * f['x'].dtype.itemsize
    return {'assignments': assignment, 'output': output,
            'statuses': ['processed' if e >= 0 else 'overflow' for e in assignment],
            'dispatch_bytes': dispatch}


def benchmark(repeats=9):
    if repeats < 3:
        raise ValueError('at least three measured samples required')
    cases = []
    for n, width, distribution in [(256, 16, 'balanced'), (1024, 32, 'balanced'), (1024, 32, 'hot'), (257, 17, 'balanced')]:
        f = make_fixture(n, width, 4, 20261209, distribution)
        capacity = max(1, n // 3)
        reference = execute(f, capacity, 'serial')
        measurements = {}
        for mode in ('serial', 'grouped'):
            for _ in range(2): execute(f, capacity, mode)
            times = []
            for _ in range(repeats):
                start = time.perf_counter_ns()
                result = execute(f, capacity, mode)
                times.append((time.perf_counter_ns() - start) / 1e6)
            tracemalloc.start()
            execute(f, capacity, mode)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            error = float(np.max(np.abs(reference['output'] - result['output'])))
            measurements[mode] = {'median_ms': statistics.median(times), 'p95_ms': sorted(times)[math.ceil(len(times) * .95) - 1],
                                  'samples_ms': times, 'traced_peak_bytes': peak, 'max_abs_error': error,
                                  'assignments_match': bool(np.array_equal(reference['assignments'], result['assignments']))}
        cases.append({'tokens': n, 'width': width, 'experts': 4, 'distribution': distribution,
                      'capacity': capacity, 'processed': reference['statuses'].count('processed'),
                      'overflow': reference['statuses'].count('overflow'), 'dispatch_bytes': reference['dispatch_bytes'],
                      'input_sha256': hashlib.sha256(f['x'].tobytes()+f['scores'].tobytes()).hexdigest(),
                      'measurements': measurements})
    source_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return {'schema_version': 1, 'backend': 'NumPy CPU float64', 'source_sha256': source_hash,
            'environment': {'python': sys.version.split()[0], 'numpy': np.__version__, 'platform': platform.platform(),
                            'thread_limits': {k: os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS')}},
            'seed': 20261209, 'warmup': 2, 'repeats': repeats,
            'scope': 'Real CPU expert outputs; logical dispatch payload only. No GPU/network timing, backward pass, or multi-expert combine.',
            'timing_scope': 'Wall time for validation, routing, CPU expert arithmetic, scatter and logical dispatch accounting; fixture allocation excluded',
            'numeric_contract': 'float64 arrays only; nonfinite expert affine results fail before tanh; finite outputs are compared with serial reference',
            'memory_scope': 'tracemalloc peak for one execution after fixture allocation; not process RSS or GPU memory',
            'cases': cases}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    parser.add_argument('--repeats', type=int, default=9)
    args = parser.parse_args()
    report = benchmark(args.repeats)
    text = json.dumps(report, indent=2) + '\n'
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text)
    print(text)
