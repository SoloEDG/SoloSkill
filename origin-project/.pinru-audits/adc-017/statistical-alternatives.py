"""Second author probe run. Cross-check different factorizations and decisive boundary cases."""
from collections import defaultdict
import importlib.util
import itertools
import json
import math
from pathlib import Path
import random
import statistics
import time

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("path_oracle", HERE / "statistical-probes.py")
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)
from types import SimpleNamespace

Z = model.ZERO
add = model.add_to
sumlogs = model.sumlogs


def context(frames, labels):
    symbols, incoming, following, ends = model.graph(labels)
    alpha = [[0] + [Z] * (len(symbols) - 1)]
    for row in frames:
        alpha.append([row[symbol] + sumlogs(alpha[-1][p] for p in incoming[state])
                      for state, symbol in enumerate(symbols)])
    suffix = [[Z] * len(symbols) for _ in frames]
    if frames:
        for state in ends:
            suffix[-1][state] = 0
        for stop in range(len(frames) - 2, -1, -1):
            suffix[stop] = [sumlogs(frames[stop + 1][symbols[q]] + suffix[stop + 1][q] for q in following[state])
                            for state in range(len(symbols))]
    return SimpleNamespace(symbols=symbols, incoming=incoming, following=following, ends=ends,
                           alpha=alpha, suffix=suffix,
                           mass=sumlogs(alpha[-1][state] for state in ends))


def first_hit_suffix(frames, labels, thresholds):
    matrix = context(frames, labels)
    output = {}
    for threshold in thresholds:
        live = [{0: 0}, *({} for _ in matrix.symbols[1:])]
        counts = {}
        for t, row in enumerate(frames):
            next_live = [{} for _ in matrix.symbols]
            for s, symbol in enumerate(matrix.symbols):
                for previous in matrix.incoming[s]:
                    for length, old_mass in live[previous].items():
                        mass = old_mass + row[symbol]
                        new_length = 0 if symbol else length + 1
                        if new_length < threshold:
                            add(next_live[s], new_length, mass)
                        elif matrix.suffix[t][s] != Z:
                            add(counts, model.blank_region(s, len(matrix.symbols)),
                                mass + matrix.suffix[t][s])
            live = next_live
        below = sumlogs(m for state in matrix.ends for m in live[state].values())
        if below != Z:
            counts["below"] = below
        output[threshold] = model.normalized(counts, matrix.mass)
    return output


def paired_prefix_suffix(frames, labels, terms):
    matrix = context(frames, labels)
    result = {}
    for i, (first, from_a, to_a, second, from_b, to_b) in enumerate(terms):
        a = (2 * first + 1, from_a, to_a, 1)
        b = (2 * second + 1, from_b, to_b, 2)
        if first > second:
            a, b = b, a
        sa, alo, ahi, amask = a
        sb, blo, bhi, bmask = b
        pending = {}
        cells = {}
        for t, row in enumerate(frames):
            prefix = sumlogs(matrix.alpha[t][p] for p in matrix.incoming[sa] if p != sa) + row[matrix.symbols[sa]]
            a_cell = amask if alo <= t < ahi else 0
            b_cell = bmask if blo <= t < bhi else 0
            if sa == sb:
                output_mass = prefix + matrix.suffix[t][sa]
                if output_mass != Z:
                    add(cells, a_cell | b_cell, output_mass)
                continue
            next_pending = {}
            suffix = row[matrix.symbols[sb]] + matrix.suffix[t][sb]
            if suffix != Z:
                for p in matrix.incoming[sb]:
                    if p == sb:
                        continue
                    for cell, mass in pending.get(p, {}).items():
                        add(cells, cell | b_cell, mass + suffix)
            for s in range(sa, sb):
                current = {}
                for p in matrix.incoming[s]:
                    for cell, mass in pending.get(p, {}).items():
                        add(current, cell, mass + row[matrix.symbols[s]])
                if s == sa and prefix != Z:
                    add(current, a_cell, prefix)
                next_pending[s] = current
            pending = next_pending
        result[i] = model.normalized(cells, matrix.mass)
    return result


def duration_live(frames, labels):
    matrix = context(frames, labels)
    if matrix.mass == Z:
        return {i: None for i in range(len(labels))}
    result = {}
    for i, symbol in enumerate(labels):
        s = 2 * i + 1
        active = {}
        masses = {}
        for t, row in enumerate(frames):
            current = {duration + 1: weight + row[symbol] for duration, weight in active.items()}
            entry = sumlogs(matrix.alpha[t][pred] for pred in matrix.incoming[s] if pred != s)
            if entry != Z:
                current[1] = entry + row[symbol]
            if t + 1 == len(frames):
                leave = 0 if s in matrix.ends else Z
            else:
                leave = sumlogs(frames[t + 1][matrix.symbols[succ]] + matrix.suffix[t + 1][succ]
                                for succ in matrix.following[s] if succ != s)
            if leave != Z:
                for duration, weight in current.items():
                    add(masses, duration, weight + leave)
            active = current
        result[i] = model.normalized(masses, matrix.mass)
    return result


def assess_durations(distributions, labels, observations, weight=1):
    observations = dict(observations)
    grouped = {False: defaultdict(float), True: defaultdict(float)}
    for occurrence, pmf in distributions.items():
        group = grouped[occurrence > 0 and labels[occurrence] == labels[occurrence - 1]]
        observation = observations.get(occurrence)
        if observation is None:
            group["missing"] += weight
        elif pmf is None:
            group["unreachable"] += weight
        else:
            lo, hi = observation
            support = sumlogs(value for duration, value in pmf.items() if duration >= lo and (hi is None or duration <= hi))
            if support == Z:
                group["unsupported"] += weight
            else:
                group["finite"] += weight
                group["weighted_log_support"] += weight * support
    return grouped


def numeric_cases():
    t = 7
    frames = [(0, 0)] * t
    labels = (1, 1)
    terms = [(0, 0, 1, 1, 0, 3), (0, 1, 5, 1, 0, 3), (1, 0, 3, 0, 0, 1),
             (0, 0, 3, 0, 2, 5), (0, 0, 0, 1, 0, 7)]
    oracle_tables = model.brute_pair(model.brute(frames, labels), terms)
    paired = paired_prefix_suffix(frames, labels, terms)
    model.check_same(oracle_tables, paired)
    one = {k: round(70 * math.exp(v)) for k, v in paired[0].items()}
    two = {k: round(70 * math.exp(v)) for k, v in paired[1].items()}
    assert one == {0: 35, 1: 30, 3: 5}
    assert two == {0: 30, 1: 35, 2: 5}

    pattern = (1,0,0,1,0,0,0,1)
    strong = [(-900, 0) if symbol else (0, -900) for symbol in pattern]
    limits = (1, 4, 6)
    hits = first_hit_suffix(strong, (1,1,1), limits)
    model.check_same(model.brute_blanks(model.brute(strong, (1,1,1)), limits), hits)
    log_hit = hits[4]["interior"]
    assert log_hit < -1000 and math.exp(log_hit) == 0 and "interior" not in hits[6]

    repeated = [(-900, 0), (0, -900), (0, -900), (-900, 0), (-900, 0), (-900, 0)]
    exact_duration = duration_live(repeated, labels)
    model.check_same(model.brute_duration(model.brute(repeated, labels), labels), exact_duration)
    checked = assess_durations(exact_duration, labels, {0: (1, 1), 1: (1, 1)}, 3)
    assert checked[False]["finite"] == checked[True]["finite"] == 3
    assert checked[True]["weighted_log_support"] < -5000
    assert math.exp(exact_duration[1][1]) == 0 and math.isfinite(exact_duration[1][1])
    censored = assess_durations(exact_duration, labels, {0: (2, None), 1: (5, None)}, 2)
    assert censored[True]["unsupported"] == 2 and censored[False]["finite"] == 2
    absent = assess_durations({0: None, 1: None}, labels, {1: (1, None)}, 7)
    assert absent[True]["unreachable"] == 7 and absent[False]["missing"] == 7

    rare_tables = paired_prefix_suffix(repeated, labels, [(0, 1, 2, 1, 4, 5)])
    rare_pair = rare_tables[0][3]
    assert rare_pair < -1000 and math.exp(rare_pair) == 0
    model.check_same(rare_tables, model.brute_pair(model.brute(repeated, labels), [(0, 1, 2, 1, 4, 5)]))
    print(json.dumps({
        "G04": {"positive_underflow_log": log_hit, "absent_threshold": 6},
        "G06": {"equal_marginal_cells": [one, two], "rare_joint_log": rare_pair,
                "same_occurrence_and_reverse_check": True},
        "F05": {"exact_1_duration_log_for_second": exact_duration[1][1],
                "exact": checked, "right_censored": censored, "absent": absent},
    }), flush=True)


def alternative_oracles():
    rng = random.Random(5830)
    max_error = dict.fromkeys(("G04", "G06", "F05"), 0.0)
    for i in range(175):
        t = rng.randrange(9)
        labels = tuple(rng.randrange(1,3) for _ in range(rng.randrange(5)))
        frames = model.shift([tuple(rng.randrange(-250, 251) for _ in range(3)) for _ in range(t)])
        limits = [1, 2, 4, 8]
        terms = []
        if labels:
            for _ in range(7):
                a, b = sorted((rng.randrange(t+1), rng.randrange(t+1)))
                c, d = sorted((rng.randrange(t+1), rng.randrange(t+1)))
                terms.append((rng.randrange(len(labels)), a,b,rng.randrange(len(labels)),c,d))
        paths = list(model.brute(frames, labels))
        cases = (
            ("G04", model.brute_blanks(paths, limits), first_hit_suffix(frames, labels, limits)),
            ("G06", model.brute_pair(paths, terms), paired_prefix_suffix(frames, labels, terms)),
            ("F05", model.brute_duration(paths, labels), duration_live(frames, labels)),
        )
        for slot, oracle, candidate in cases:
            max_error[slot] = max(max_error[slot], model.check_same(oracle, candidate))
    print(json.dumps({"randomized_exact_rows": 175, "max_error": max_error}), flush=True)


def timed():
    rng = random.Random(481)
    cases = []
    for sample in range(24):
        t = 224 + 8 * (sample % 5)
        labels = tuple(rng.randrange(1, 5) for _ in range(18))
        frames = model.shift([tuple(rng.uniform(-4,4) for _ in range(5)) for _ in range(t)])
        terms = [(a, k, k+16, a+1,k+8,k+40)
                 for a,k in zip(range(0,16,2), (31,49,65,94,119,132,153,171))]
        observations = {i: (1+i%4, 1+i%4 if i%3 == 0 else (8+i%4 if i%3 == 1 else None))
                        for i in range(18)}
        cases.append((frames, labels, terms, observations))
    variants = [
        ("G04", lambda f,l,q,o: first_hit_suffix(f,l,(2,4,8,16))),
        ("G06", lambda f,l,q,o: paired_prefix_suffix(f,l,q)),
        ("F05", lambda f,l,q,o: (lambda p: (p, assess_durations(p,l,o)))(duration_live(f,l))),
    ]
    for slot, execute in variants:
        elapsed = []
        for _ in range(5):
            start = time.perf_counter()
            output = [execute(*case) for case in cases]
            elapsed.append(time.perf_counter() - start)
            assert len(output) == 24
        print(json.dumps({"slot": slot, "timings_s": elapsed, "median_s": statistics.median(elapsed)}), flush=True)


if __name__ == "__main__":
    import sys
    numeric_cases()
    alternative_oracles()
    if "--timed" in sys.argv:
        timed()
