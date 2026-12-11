"""Same-semantics complete-episode baseline and explicit resource accounting."""
import json
import platform
import random
import statistics
import time
import tracemalloc
from arl.episodes import EpisodeLearner
from arl.fragments import Fragment
from arl.learner import TrainState, update
from arl.model import Policy
from arl.sampling import Actor


def initial():
    return TrainState(Policy(4, (0.6, 0.3, 0.2, -0.4, 0.2, 0.8, -0.1)),
                      (0.2, -0.3, 0.4, 0.1, 0.5, -0.2, 0.1), 7)


def workload():
    result = []
    for actor in range(32):
        a = Actor(actor, seed=23)
        for i in range(16):
            p = Policy(i % 3, tuple(w + (i % 3)*0.03 for w in Policy().theta))
            result.append(a.sample(p, 8))
    random.Random(23).shuffle(result)
    return tuple(result)


def complete(fs):
    groups = {}
    for f in fs:
        groups.setdefault((f.actor, f.episode), []).append(f)
    result = []
    for key, group in sorted(groups.items()):
        group.sort(key=lambda f: f.start)
        rows = tuple(row for f in group for row in f.rows)
        if group[0].start == 0 and (rows[-1].terminated or rows[-1].truncated):
            result.append(Fragment(*key, 0, max(f.version for f in group), 0.0, rows))
    return result


def reference(fs):
    return update(initial(), complete(fs))


def candidate(fs, duplicates=False):
    e = EpisodeLearner(initial())
    for f in fs:
        e.receive(f)
        if duplicates:
            peak = e.peak_retained_rows
            e.receive(f)
            assert peak == e.peak_retained_rows
    return e, e.commit()


def measure(fn, fs):
    fn(fs)  # exactly one warmup
    samples = []
    for _ in range(5):
        start = time.perf_counter()
        out = fn(fs)
        samples.append(time.perf_counter()-start)
    # README scope: prebuilt input excluded, output retained.
    tracemalloc.start()
    out = fn(fs)
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    # Task scope: input allocations AND collector and output retained.
    del out
    tracemalloc.start()
    tracked_input = workload()
    out = fn(tracked_input)
    full_current, full_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {"seconds": samples, "median_seconds": statistics.median(samples),
            "update_current_bytes": current, "update_peak_bytes": peak,
            "input_and_output_current_bytes": full_current,
            "input_and_output_peak_bytes": full_peak}


def main():
    fs = workload()
    engine, actual = candidate(fs)
    expected = reference(fs)
    state, results = actual
    refstate, refresults = expected
    def flatten(state, results):
        return (*state.policy.theta, *state.momentum,
                *(x for r in results for x in (r.loss, *r.targets, *r.advantages, *r.gradient)))
    error = max(abs(a-b) for a, b in zip(flatten(state, results), flatten(refstate, refresults)))
    assert error <= 1e-10
    assert engine.retained_rows == sum(len(f.rows) for f in fs)
    report = {"environment": platform.platform(), "python": platform.python_version(),
              "seed": 23, "actors": 32, "fragments_per_actor": 16, "max_length": 8,
              "input_fragments": len(fs), "input_effective_rows": engine.retained_rows,
              "complete_episodes": len(results), "trained_rows": sum(r.count for r in results),
              "pending_rows": engine.retained_rows-sum(r.count for r in results),
              "max_absolute_error": error,
              "peak_retained_original_rows": engine.peak_retained_rows,
              "additional_raw_transition_objects": 0,
              "additional_raw_row_slots": 0,
              "reference": measure(reference, fs),
              "candidate": measure(candidate, fs),
              "candidate_with_duplicates": measure(lambda fs: candidate(fs, True), fs),
              "scope": "time: prebuilt input, update incl collector, outputs retained; separate tracemalloc runs: README update scope and task input+update+results scope; excludes interpreter/startup/IPC. No time threshold asserted."}
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
