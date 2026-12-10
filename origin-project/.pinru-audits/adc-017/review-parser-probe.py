"""Independent counterexamples for frozen parser task review."""
from contextlib import contextmanager
from dataclasses import replace
import io
import itertools
import json
import math
from pathlib import Path
import resource
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "adc-017"))
from alignlab import data, train

NINF = -math.inf
WEIGHTS = ((0.0, 0.25, -0.125), (0.0, -0.5, 0.25), (0.0, 0.125, 0.375))
MODEL = train.Model(WEIGHTS, ((0.125, -0.25, 0.25),) * len(WEIGHTS))


@contextmanager
def substitute(namespace, key, replacement):
    previous = getattr(namespace, key)
    setattr(namespace, key, replacement)
    try:
        yield
    finally:
        setattr(namespace, key, previous)


def logsum(values):
    peak = max(values)
    if peak == NINF:
        return NINF
    return peak + math.log(math.fsum(math.exp(value - peak) for value in values))


def run_contribution(model, sample):
    runs = sample.frames
    labels = sample.labels
    time = sum(count for count, _ in runs)
    if time < len(labels) + sum(a == b for a, b in zip(labels, labels[1:])):
        return sample.key, sample.weight, None, ()
    size = 2 * len(labels) + 1
    symbols = [0] * size
    symbols[1::2] = labels
    enter = [[j for j in (s, s - 1, s - 2) if j >= 0 and
              (j >= s - 1 or (symbols[s] and symbols[s] != symbols[j]))] for s in range(size)]
    leave = [[j for j in range(s, min(size, s + 3)) if s in enter[j]] for s in range(size)]
    gradient = [[0.0] * (model.width + 1) for _ in range(model.vocab)]

    def block(row):
        vector = (1, *row)
        logits = [math.fsum(k * x for k, x in zip(weight, vector)) for weight in model.weights]
        partition = logsum(logits)
        logp = [score - partition for score in logits]
        return vector, logp

    row_struct = struct.Struct(f"<{size}d")
    forward = [0.0] + [NINF] * (size - 1)
    terminal = [0.0 if s >= size - 2 else NINF for s in range(size)]
    backward = terminal
    with tempfile.TemporaryFile() as spool:
        for count, row in runs:
            _, logp = block(row)
            for _ in range(count):
                forward = [logsum([forward[j] for j in enter[s]]) + logp[symbol]
                           for s, symbol in enumerate(symbols)]
                spool.write(row_struct.pack(*forward))
        loss = -logsum(forward[-2:])
        t = time
        for count, row in reversed(runs):
            vector, logp = block(row)
            probabilities = tuple(math.exp(p) for p in logp)
            for _ in range(count):
                t -= 1
                spool.seek(t * row_struct.size)
                emitted = row_struct.unpack(spool.read(row_struct.size))
                joint = [a + b for a, b in zip(emitted, backward)]
                peak = max(joint)
                posterior = [0.0] * model.vocab
                for symbol, joint_weight in zip(symbols, joint):
                    posterior[symbol] += math.exp(joint_weight - peak)
                mass = math.fsum(posterior)
                for k, probability in enumerate(probabilities):
                    g = probability - posterior[k] / mass
                    for column, x in enumerate(vector):
                        gradient[k][column] += g * x
                backward = [logsum([backward[j] + logp[symbols[j]] for j in leave[s]])
                            for s in range(size)]
    return sample.key, sample.weight, loss, gradient


def record(runs, labels=(1, 1, 2), key="测"):
    return (json.dumps({"id": key, "frames": runs, "labels": labels,
                        "weight": 2.25}, ensure_ascii=False) + "\n").encode()


def read_runs(chunks):
    class Chunks:
        def read(self, limit):
            return next(iterator, b"")

    original = data._sample

    def adapt(raw):
        if not isinstance(raw, dict) or not isinstance(raw.get("frames"), list):
            return original(raw)
        rows = raw["frames"]
        runs = []
        for segment in rows:
            if isinstance(segment, dict) and set(segment) == {"count", "feature"}:
                count = segment["count"]
                if type(count) is not int or count < 1:
                    raise ValueError("positive frame count required")
                runs.append((count, segment["feature"]))
            else:
                runs.append((1, segment))
        validated = original({**raw, "frames": [row for _, row in runs]})
        return replace(validated, frames=tuple((count, row) for (count, _), row
                                             in zip(runs, validated.frames)))

    iterator = iter(x for x in chunks if x)
    with substitute(data, "_sample", adapt):
        yield from data.read_samples(Chunks(), chunk_size=4096)


def gen_probe(count):
    runs = [[0.375, 1], {"count": count, "feature": [1, -0.125]},
            {"count": 2, "feature": [0.75, 0.25]}]
    packet = record(runs)
    if count < 100:
        for split in range(len(packet) + 1):
            assert tuple(read_runs([packet[:split], packet[split:]])) == tuple(read_runs([packet]))
        for cut in range(1, len(packet) - 1):
            try:
                assert list(read_runs([packet[:cut]])) == []
            except data.SampleError:
                pass
        assert len(list(read_runs([packet[:-1]]))) == 1
    rows = tuple(read_runs(packet[i:i + 4096] for i in range(0, len(packet), 4096)))
    past = train._contribution
    with substitute(train, "_contribution", run_contribution):
        result, report = train.step(MODEL, rows)
    output = {"compressed_bytes": len(packet), "repeat": count,
              "rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
              "result": {"weights": result.weights, "velocity": result.velocity, "report": report}}
    if count < 100:
        dense = replace(rows[0], frames=tuple(row for n, row in rows[0].frames for _ in range(n)))
        expected = train.step(MODEL, (dense,))
        compare(output["result"], expected)
        assert past is train._contribution
    return output


def gen_dense(count):
    r = [{"count": count, "feature": [1, -0.125]}]
    wire = record([[0.375, 1], *r, {"count": 2, "feature": [0.75, 0.25]}])
    row, = read_runs([wire])
    dense = replace(row, frames=tuple(x for n, x in row.frames for _ in range(n)))
    return train.step(MODEL, (dense,))


def compare(got, expected):
    model, report = expected
    differences = {"loss": abs(got["report"]["loss"] - report["loss"])}
    assert {k: v for k, v in got["report"].items() if k != "loss"} == {
        k: v for k, v in report.items() if k != "loss"
    }
    for name in ("weights", "velocity"):
        differences[name] = max(abs(a - b) for row, ref in zip(got[name], getattr(model, name))
                                for a, b in zip(row, ref))
    assert max(differences.values()) <= 1e-6, differences
    return differences


def brute_clock(case):
    p, begin, end, width, residues, intervals, features = case
    domains = [tuple(t for t in range(begin, end) if t % p == value) for value in residues]
    paths, first, uncertain = 0, None, None
    for timeline in itertools.product(*domains):
        edges = tuple(b - a for a, b in zip((begin, *timeline), (*timeline, end)))
        if not all(lo <= gap <= hi for gap, (lo, hi) in zip(edges, intervals)):
            continue
        paths += 1
        windows = {}
        for t, v in zip(timeline, features):
            w = (t - begin) // width
            windows[w] = windows.get(w, 0) + v
        if first is None:
            first = windows
        else:
            choices = {w for w in first.keys() | windows.keys() if first.get(w) != windows.get(w)}
            if choices:
                candidate = min(choices)
                uncertain = candidate if uncertain is None else min(uncertain, candidate)
    return (paths, ["impossible"] if first is None else
            (["ambiguous", uncertain] if uncertain is not None else sorted(first.items())))


def clock_probe():
    import importlib.util
    spec = importlib.util.spec_from_file_location("author_clock", Path(__file__).with_name("parser-clock.py"))
    author = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(author)

    cases = {
        "correlated_sign_cancellation":
            (8, 0, 24, 8, [1, 2, 3, 7], [(1, 1), (1, 10), (1, 1), (4, 12), (9, 9)], [5, 2, -2, 3]),
        "absent_zero_first_unstable_after_first":
            (8, 0, 32, 8, [1, 3, 1], [(1, 1), (10, 18), (6, 14), (7, 7)], [5, 0, 3]),
        "left_endpoint":
            (4, 0, 8, 4, [0], [(0, 0), (8, 8)], [3]),
        "contradiction":
            (4, 0, 8, 4, [3], [(1, 1), (5, 7)], [3]),
        "partial_last_window_nonzero_absolute_begin":
            (4, 11, 18, 4, [0, 1], [(1, 1), (5, 5), (1, 1)], [2, 3]),
    }
    expected = [
        (2, [(0, 5), (1, 3)]), (2, ["ambiguous", 1]), (1, [(0, 3)]),
        (0, ["impossible"]), (1, [(0, 2), (1, 3)])
    ]

    for (name, case), truth in zip(cases.items(), expected):
        actual = brute_clock(case)
        assert actual == truth, (name, actual, truth)
        routes = {}
        for route in (author.cuts, author.paths):
            try:
                routes[route.__name__] = route(case)
            except Exception as error:
                routes[route.__name__] = type(error).__name__
        print(json.dumps({"case": name, "brute": actual, "author": routes}))

    gap_count = 80
    end = 12 * gap_count
    residues = [0] * (gap_count - 1)
    gaps = [(8, 16)] * gap_count
    values = [idx % 7 - 3 for idx in range(len(residues))]
    branching = (8, 0, end, end, residues, gaps, values)
    path_count = {0: 1}
    for residue, (lo, hi) in zip([*residues, 0], gaps):
        next_count = {}
        for previous, multiplicity in path_count.items():
            for delta in range(lo, hi + 1):
                candidate = previous + delta
                if candidate % 8 == residue:
                    next_count[candidate] = next_count.get(candidate, 0) + multiplicity
        path_count = next_count
    assert path_count[end] == math.comb(gap_count, gap_count // 2)
    branching_windows = author.cuts(branching)
    assert branching_windows == author.paths(branching) == [(0, sum(values))]
    print(json.dumps({"case": "many_projectively_equal_paths", "gaps": gap_count,
                      "paths": path_count[end], "preserved_windows": len(branching_windows)}))

    times = list(range(9, 2410, 20))
    gaps = [b - a for a, b in zip([0, *times], [*times, 2420])]
    case = (32, 0, 2420, 32, [x % 32 for x in times],
            [(gap - 3, gap + 3) for gap in gaps], [2 - i % 5 for i in range(len(times))])
    _, allowed = author.limits(case)
    assert len(times) == 121 and len(allowed) == 122
    assert all(lo == hi for lo, hi in allowed)
    wire = author.wire(case)
    parsed, = author.parse(wire[i:i + 4096] for i in range(0, len(wire), 4096))
    window_values = author.cuts(parsed)
    metrics = train.step(train.Model.initialize(1, 3, 17),
                         (data.Sample("clock", tuple((v,) for _, v in window_values), (1, 1, 2), 1.125, "clock"),))
    print(json.dumps({"case": "specified_budget", "fixed_edges": len(allowed), "observations": len(times),
                      "accepted_windows": len(window_values), "report": metrics[1],
                      "rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}))


if __name__ == "__main__":
    if sys.argv[1] == "gen":
        print(json.dumps(gen_probe(int(sys.argv[2]))))
    elif sys.argv[1] == "gen-compare":
        got = json.loads(Path(sys.argv[2]).read_text())
        print(json.dumps(compare(got["result"], gen_dense(got["repeat"]))))
    else:
        clock_probe()
