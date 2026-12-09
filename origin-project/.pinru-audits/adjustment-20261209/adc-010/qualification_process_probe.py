"""Measure a normal complete multiprocess expert reference, outside the baseline."""
import concurrent.futures
import hashlib
import json
import multiprocessing
import os
import platform
import statistics
import sys
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[3] / 'adc-010'
sys.path.insert(0, str(PROJECT / 'native'))
import engine  # noqa: E402
import numpy as np  # noqa: E402


def compute_group(args):
    rows, x, weight, bias, fail = args
    if fail == 'crash':
        os._exit(7)
    if fail:
        raise RuntimeError('injected expert failure')
    affine = np.einsum('ni,ij->nj', x, weight, optimize=False) + bias
    if not np.isfinite(affine).all():
        raise FloatingPointError('expert affine result exceeded finite float64 range')
    return rows, np.tanh(affine), os.getpid()


def process_reference(pool, f, capacity, fail_expert=None, fail_mode='exception'):
    engine.validate(f)
    assignment = engine.route(f['scores'], capacity)
    jobs = []
    for expert in range(f['weights'].shape[0]):
        rows = np.flatnonzero(assignment == expert)
        if len(rows):
            jobs.append((rows, f['x'][rows], f['weights'][expert], f['bias'][expert], fail_mode if expert == fail_expert else None))
    # Do not publish a partially filled output if any worker fails.
    finished = list(pool.map(compute_group, jobs))
    output = np.zeros_like(f['x'])
    worker_pids = set()
    for rows, values, worker_pid in finished:
        output[rows] = values
        worker_pids.add(worker_pid)
    return assignment, output, sorted(worker_pids)


def measure(fn):
    for _ in range(2):
        fn()
    times = []
    for _ in range(5):
        start = time.perf_counter_ns()
        fn()
        times.append((time.perf_counter_ns() - start) / 1e6)
    return {'samples_ms': times, 'median_ms': statistics.median(times)}


def main():
    context = multiprocessing.get_context('spawn')
    cases = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=4, mp_context=context) as pool:
        for n, d, seed in [(1024, 32, 23), (4096, 32, 23), (8192, 64, 23)]:
            f = engine.make_fixture(n, d, 4, seed, 'balanced')
            capacity = n // 3
            expected = engine.execute(f, capacity, 'grouped')
            actual = process_reference(pool, f, capacity)
            assert np.array_equal(actual[0], expected['assignments'])
            error = float(np.max(np.abs(actual[1] - expected['output'])))
            assert error == 0.0
            assert actual[2] and all(pid != os.getpid() for pid in actual[2])
            cases.append({'tokens': n, 'width': d, 'experts': 4,
                          'input_sha256': hashlib.sha256(f['x'].tobytes() + f['scores'].tobytes()).hexdigest(),
                          'max_abs_error': error, 'worker_pids': actual[2],
                          'single_process': measure(lambda: engine.execute(f, capacity, 'grouped')),
                          'process_pool': measure(lambda: process_reference(pool, f, capacity))})
        f = engine.make_fixture(16, 4, 4, 2)
        fail_observed = None
        try:
            process_reference(pool, f, 16, fail_expert=0)
        except RuntimeError as exc:
            fail_observed = str(exc)
        assert fail_observed == 'injected expert failure'
        healthy_after_failure = process_reference(pool, f, 16)
        assert np.array_equal(healthy_after_failure[1], engine.execute(f, 16, 'grouped')['output'])
    crash_observed = None
    same_pool_after_crash = None
    f = engine.make_fixture(16, 4, 4, 2)
    with concurrent.futures.ProcessPoolExecutor(max_workers=4, mp_context=context) as pool:
        try:
            process_reference(pool, f, 16, fail_expert=0, fail_mode='crash')
        except concurrent.futures.process.BrokenProcessPool as exc:
            crash_observed = type(exc).__name__
        try:
            process_reference(pool, f, 16)
        except concurrent.futures.process.BrokenProcessPool as exc:
            same_pool_after_crash = type(exc).__name__
    assert crash_observed == same_pool_after_crash == 'BrokenProcessPool'
    recovery_start = time.perf_counter_ns()
    with concurrent.futures.ProcessPoolExecutor(max_workers=4, mp_context=context) as pool:
        restarted = process_reference(pool, f, 16)
    recovery_ms = (time.perf_counter_ns() - recovery_start) / 1e6
    assert np.array_equal(restarted[1], engine.execute(f, 16, 'grouped')['output'])
    report = {'project': 'adc-010', 'goal': 'G6 real multiprocess expert execution',
              'status': 'research_only', 'environment': {'platform': platform.platform(), 'python': sys.version.split()[0],
              'numpy': np.__version__, 'thread_limits': {k: os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS')}},
              'baseline_engine_sha256': hashlib.sha256((PROJECT / 'native/engine.py').read_bytes()).hexdigest(),
              'probe_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'measurement_scope': 'same preallocated fixtures; warm persistent four-process pool; includes validation, routing, per-expert serialization and IPC, worker arithmetic, result collection/scatter; excludes pool startup and fixture allocation; 2 warmups + 5 samples',
              'gap_evidence': {'baseline_backend': 'NumPy CPU single process', 'worker_pids': cases[0]['worker_pids'],
                               'actual_worker_output_matches_baseline': True},
              'failure_probe': {'task_exception': fail_observed, 'next_request_after_task_exception_matches': True,
                                'worker_crash': crash_observed, 'same_pool_next_request': same_pool_after_crash,
                                'fresh_pool_recovery_ms_including_startup': recovery_ms,
                                'fresh_pool_output_matches': True},
              'cases': cases}
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
