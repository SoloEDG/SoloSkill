"""Research probes against the frozen ADC-010 baseline; not a candidate solution."""
import hashlib
import json
import math
import os
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[3] / 'adc-010'
sys.path.insert(0, str(PROJECT / 'native'))
import engine  # noqa: E402
import numpy as np  # noqa: E402


def timed(fn, repeats=5):
    for _ in range(2):
        fn()
    samples = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        fn()
        samples.append((time.perf_counter_ns() - start) / 1e6)
    tracemalloc.start()
    fn()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {'samples_ms': samples, 'median_ms': statistics.median(samples),
            'traced_peak_bytes': peak}


def selected(scores, k=2):
    # Stable lower expert id on exact ties.
    order = np.argsort(-scores, axis=1, kind='stable')[:, :k]
    logits = np.take_along_axis(scores, order, axis=1)
    shifted = np.exp(logits - np.max(logits, axis=1, keepdims=True))
    return order, shifted / np.sum(shifted, axis=1, keepdims=True)


def all_expert_reference(f):
    order, probabilities = selected(f['scores'])
    affine = np.einsum('ni,eij->nej', f['x'], f['weights'], optimize=False) + f['bias'][None, :, :]
    all_outputs = np.tanh(affine)
    picked = np.take_along_axis(all_outputs, order[:, :, None], axis=1)
    return np.sum(picked * probabilities[:, :, None], axis=1)


def selected_expert_reference(f):
    order, probabilities = selected(f['scores'])
    result = np.zeros_like(f['x'])
    for expert in range(f['weights'].shape[0]):
        for rank in range(order.shape[1]):
            rows = np.flatnonzero(order[:, rank] == expert)
            if len(rows):
                affine = np.einsum('ni,ij->nj', f['x'][rows], f['weights'][expert], optimize=False) + f['bias'][expert]
                result[rows] += np.tanh(affine) * probabilities[rows, rank, None]
    return result


def probe_multi_expert():
    f = engine.make_fixture(2, 2, 2, 7)
    f['x'][:] = [[1.0, 0.0], [0.0, 1.0]]
    f['scores'][:] = [[0.5, 0.5], [0.5, 0.5]]
    f['weights'][:] = [np.eye(2), -np.eye(2)]
    f['bias'][:] = 0
    observed = engine.execute(f, 2, 'grouped')
    expected = all_expert_reference(f)
    assert np.allclose(expected, 0) and not np.allclose(observed['output'], expected)
    cases = []
    for n, d, e, seed in [(256, 16, 4, 31), (1024, 32, 8, 31), (2048, 32, 8, 31)]:
        fixture = engine.make_fixture(n, d, e, seed)
        dense = all_expert_reference(fixture)
        sparse = selected_expert_reference(fixture)
        error = float(np.max(np.abs(dense - sparse)))
        assert error < 5e-15
        cases.append({'tokens': n, 'width': d, 'experts': e, 'selected': 2,
                      'input_sha256': hashlib.sha256(fixture['x'].tobytes() + fixture['scores'].tobytes()).hexdigest(),
                      'max_abs_error': error,
                      'all_expert_reference': timed(lambda: all_expert_reference(fixture)),
                      'selected_expert_reference': timed(lambda: selected_expert_reference(fixture))})
    return {'baseline_gap': {'input': 'two tokens, two opposing expert transforms, tied scores',
                             'observed_top1_output': observed['output'].tolist(),
                             'two_expert_weighted_reference': expected.tolist(),
                             'status': 'observed_missing'}, 'cases': cases}


def stream_one(f, capacity, chunk_size):
    # Full output is allocated for same-result comparison; input is preallocated.
    n, d = f['x'].shape
    loads = np.zeros(f['weights'].shape[0], dtype=np.int64)
    assignment = np.full(n, -1, dtype=np.int64)
    output = np.zeros((n, d), dtype=np.float64)
    for start in range(0, n, chunk_size):
        stop = min(n, start + chunk_size)
        for i in range(start, stop):
            expert = int(np.argmax(f['scores'][i]))
            if loads[expert] < capacity:
                loads[expert] += 1
                assignment[i] = expert
                affine = np.einsum('i,ij->j', f['x'][i], f['weights'][expert], optimize=False) + f['bias'][expert]
                if not np.isfinite(affine).all():
                    raise FloatingPointError('nonfinite reference result')
                output[i] = np.tanh(affine)
    return assignment, output


def stream_grouped(f, capacity, chunk_size):
    n, d = f['x'].shape
    loads = np.zeros(f['weights'].shape[0], dtype=np.int64)
    assignment = np.full(n, -1, dtype=np.int64)
    output = np.zeros((n, d), dtype=np.float64)
    for start in range(0, n, chunk_size):
        stop = min(n, start + chunk_size)
        for i, expert in enumerate(np.argmax(f['scores'][start:stop], axis=1), start):
            if loads[expert] < capacity:
                loads[expert] += 1
                assignment[i] = expert
        for expert in range(f['weights'].shape[0]):
            rows = np.flatnonzero(assignment[start:stop] == expert) + start
            if len(rows):
                affine = np.einsum('ni,ij->nj', f['x'][rows], f['weights'][expert], optimize=False) + f['bias'][expert]
                if not np.isfinite(affine).all():
                    raise FloatingPointError('nonfinite reference result')
                output[rows] = np.tanh(affine)
    return assignment, output


def probe_global_capacity():
    small = engine.make_fixture(10, 3, 2, 11, 'hot')
    full = engine.execute(small, 3, 'serial')
    left = engine.execute({**small, **{k: v[:5] for k, v in small.items() if k in ('ids', 'samples', 'x', 'scores', 'source_devices')}}, 3, 'serial')
    right = engine.execute({**small, **{k: v[5:] for k, v in small.items() if k in ('ids', 'samples', 'x', 'scores', 'source_devices')}}, 3, 'serial')
    observed = int(np.count_nonzero(left['assignments'] >= 0) + np.count_nonzero(right['assignments'] >= 0))
    expected = int(np.count_nonzero(full['assignments'] >= 0))
    assert (observed, expected) == (6, 3)
    cases = []
    for n, d, distribution, seed in [(1024, 32, 'hot', 19), (1024, 32, 'balanced', 19), (4096, 32, 'hot', 19)]:
        f = engine.make_fixture(n, d, 4, seed, distribution)
        capacity = n // 4
        baseline = engine.execute(f, capacity, 'grouped')
        serial = stream_one(f, capacity, 64)
        assert np.array_equal(baseline['assignments'], serial[0])
        error = float(np.max(np.abs(baseline['output'] - serial[1])))
        assert error < 5e-15
        grouped = stream_grouped(f, capacity, 64)
        assert np.array_equal(baseline['assignments'], grouped[0])
        assert np.max(np.abs(baseline['output'] - grouped[1])) < 5e-15
        cases.append({'tokens': n, 'width': d, 'distribution': distribution, 'chunk_size': 64,
                      'capacity_per_expert': capacity, 'max_abs_error': error,
                      'full_buffer_reference': timed(lambda: engine.execute(f, capacity, 'grouped')),
                      'chunk_counter_reference': timed(lambda: stream_one(f, capacity, 64)),
                      'chunk_grouped_reference': timed(lambda: stream_grouped(f, capacity, 64))})
    return {'baseline_gap': {'input': '10 hot tokens in two 5-token chunks, capacity 3',
                             'observed_independent_chunk_processed': observed,
                             'expected_one_logical_batch_processed': expected,
                             'status': 'observed_missing'}, 'cases': cases}


if __name__ == '__main__':
    report = {'project': 'adc-010', 'purpose': 'qualification research only, no prompt or P6 verdict',
              'environment': {'platform': platform.platform(), 'python': sys.version.split()[0], 'numpy': np.__version__,
                              'thread_limits': {k: os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS')}},
              'source_sha256': hashlib.sha256((PROJECT / 'native/engine.py').read_bytes()).hexdigest(),
              'probe_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'measurement_scope': 'preallocated input; wall time includes entire Python reference; tracemalloc tracks allocations made during one call; 2 warmups and 5 samples',
              'multi_expert': probe_multi_expert(), 'global_capacity': probe_global_capacity()}
    print(json.dumps(report, indent=2, allow_nan=False))
