"""Executable task acceptance: fixed thresholds, full arrays, all raw rounds."""
import os
for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'):
    os.environ[name] = '1'
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import json
import platform
import statistics
import time
import tracemalloc
from dataclasses import replace
import numpy as np
from contrastive.engine import Trainer, reference
from contrastive.pairs import synthetic
from contrastive.state import State

LIMIT = 5_548_984
TOL = 1e-11


def measured(call):
    tracemalloc.start()
    start = time.perf_counter()
    try:
        result = call()
        peak = tracemalloc.get_traced_memory()[1]
        elapsed = time.perf_counter() - start
    finally:
        tracemalloc.stop()
    return result, peak, elapsed


def compare(got, report, expected, ref):
    errors = {}
    for name in ('params', 'm', 'v'):
        errors[name] = max(float(np.max(np.abs(getattr(got, name)[k] - v)))
                           for k, v in getattr(expected, name).items())
    errors['gradients'] = max(float(np.max(np.abs(report['gradients'][k] - v)))
                              for k, v in ref['gradients'].items())
    for name in ('loss', 'scale_gradient'):
        errors[name] = abs(report[name] - ref[name])
    for name in ('log_scale', 'scale_m', 'scale_v'):
        errors[name] = abs(getattr(got, name) - getattr(expected, name))
    assert got.step == expected.step
    assert max(errors.values()) <= TOL, errors
    return errors


def save_arrays(arrays, prefix, state, report):
    for group in ('params', 'm', 'v'):
        for key, value in getattr(state, group).items():
            arrays[f'{prefix}/{group}/{key}'] = value
    for key, value in report['gradients'].items():
        arrays[f'{prefix}/gradients/{key}'] = value
    for key in ('loss', 'scale_gradient'):
        arrays[f'{prefix}/{key}'] = report[key]
    for key in ('log_scale', 'scale_m', 'scale_v', 'step'):
        arrays[f'{prefix}/{key}'] = getattr(state, key)


def run(output=None):
    data = synthetic(1024, 8, 6, seed=122)
    initial = State.fresh(8, 6, 1024, 16, seed=122)
    small = data[:128]
    reference(initial, small)
    baseline = []
    for _ in range(5):
        result, peak, elapsed = measured(lambda: reference(initial, small))
        baseline.append(dict(peak=peak, seconds=elapsed))
        del result
    arrays = {}
    records = []
    # Every case retains the full task model and all 1024 occurrences.
    cases = [('random', data, initial),
             ('zero_left', [replace(p, left=(0.,) * 8) for p in data], initial),
             ('zero_right', [replace(p, right=(0.,) * 6) for p in data], initial),
             ('saturated', data, replace(initial, params={
                 k: (v * 40 if k.endswith('w1') else v.copy())
                 for k, v in initial.params.items()}))]
    for case, pairs, state in cases:
        for counts in ([1, 0, 1023], [341, 342, 341]):
            label = case + '_' + '_'.join(map(str, counts))
            with Trainer(3) as trainer:
                trainer.step(state, pairs, counts)  # warmup, excluded
                rounds = []
                for round_no in range(5):
                    (got, report), peak, elapsed = measured(lambda: trainer.step(state, pairs, counts))
                    assert peak <= LIMIT, (label, 'parent', peak)
                    assert max(report['worker_traced_peak_bytes']) <= LIMIT, (label, report)
                    assert len(set(report['worker_pids'])) == 3
                    assert os.getpid() not in report['worker_pids']
                    rounds.append(dict(parent_peak=peak, worker_peaks=report['worker_traced_peak_bytes'],
                                       worker_pids=report['worker_pids'], seconds=elapsed))
                    del got, report
                got_state = ref_state = state
                steps = []
                for step in range(1, 4):
                    ref_state, ref = reference(ref_state, pairs)
                    got_state, report = trainer.step(got_state, pairs, counts)
                    errors = compare(got_state, report, ref_state, ref)
                    steps.append(dict(step=step, loss=report['loss'], scale_gradient=report['scale_gradient'], errors=errors))
                    save_arrays(arrays, f'{label}/step{step}/actual', got_state, report)
                    save_arrays(arrays, f'{label}/step{step}/reference', ref_state, ref)
                before = state.fingerprint()
                try:
                    trainer.step(state, pairs, counts, crash_rank=2, crash_phase='after_backward')
                except RuntimeError:
                    pass
                else:
                    raise AssertionError('worker failure was not propagated')
                assert state.fingerprint() == before
                recovered, report = trainer.step(state, pairs, counts)
                expected, ref = reference(state, pairs)
                compare(recovered, report, expected, ref)
                # Reject a candidate after every worker has finished backward.
                invalid = replace(state, lr=float('inf'))
                before = state.fingerprint()
                with np.errstate(invalid='ignore'):
                    try:
                        trainer.step(invalid, pairs, counts)
                    except ValueError:
                        pass
                    else:
                        raise AssertionError('invalid candidate published')
                assert state.fingerprint() == before
                recovered, report = trainer.step(state, pairs, counts)
                compare(recovered, report, expected, ref)
            records.append(dict(case=label, counts=counts, rounds=rounds, steps=steps,
                                median_seconds=statistics.median(r['seconds'] for r in rounds),
                                failure_recovery=True))
    result = dict(limit_bytes=LIMIT, tolerance=TOL, python=sys.version, numpy=np.__version__,
                  platform=platform.platform(), baseline_128=baseline, cases=records,
                  protocol='threads1; warmup1/repeat5; parent entire step; workers from received raw input/model through gradient send; Python+NumPy tracemalloc; no startup')
    if output:
        output = Path(output)
        output.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(output / 'bounded_arrays.npz', **arrays)
        (output / 'bounded_results.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


if __name__ == '__main__':
    result = run(Path(__file__).parent / 'results')
    print(json.dumps(result, indent=2))
