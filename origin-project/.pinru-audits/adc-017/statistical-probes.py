"""Author-side path oracle, polynomial references and explicit budget measurements."""
import argparse
from collections import defaultdict
import itertools
import json
import math
from pathlib import Path
import random
import statistics
import time

ZERO = -math.inf


def combine(a, b):
    if b > a:
        a, b = b, a
    return a if b == ZERO else a + math.log1p(math.exp(b - a))


def add_to(records, key, mass):
    records[key] = combine(records.get(key, ZERO), mass)


def sumlogs(masses):
    total = ZERO
    for mass in masses:
        total = combine(total, mass)
    return total


def normalized(masses, total):
    return {key: weight - total for key, weight in masses.items()} if total != ZERO else None


def graph(labels):
    symbols = tuple(itertools.chain((0,), itertools.chain.from_iterable((label, 0) for label in labels)))
    incoming = [(0,)]
    for state in range(1, len(symbols)):
        previous = [state, state - 1]
        if state > 1 and symbols[state] and symbols[state] != symbols[state - 2]:
            previous.append(state - 2)
        incoming.append(tuple(previous))
    following = [[] for _ in symbols]
    for state, previous in enumerate(incoming):
        for pred in previous:
            following[pred].append(state)
    return symbols, incoming, following, tuple(range(max(0, len(symbols) - 2), len(symbols)))


def shift(frames):
    return [tuple(value - max(row) for value in row) for row in frames]


def brute(frames, labels):
    alphabet = sorted(set(labels) | {0})
    for path in itertools.product(alphabet, repeat=len(frames)):
        blocks = tuple((symbol, len(tuple(items))) for symbol, items in itertools.groupby(path))
        if tuple(symbol for symbol, _ in blocks if symbol) != labels:
            continue
        mass = math.fsum(frames[t][symbol] for t, symbol in enumerate(path))
        yield blocks, mass


def blank_region(index, size):
    if size == 1:
        return "only"
    if index == 0:
        return "leading"
    if index == size - 1:
        return "trailing"
    return "interior"


def brute_blanks(paths, thresholds):
    records = {limit: {} for limit in thresholds}
    for blocks, mass in paths:
        for limit in thresholds:
            hit = next((blank_region(i, len(blocks)) for i, (symbol, length) in enumerate(blocks)
                        if symbol == 0 and length >= limit), "below")
            add_to(records[limit], hit, mass)
    return {limit: normalized(counts, sumlogs(counts.values())) for limit, counts in records.items()}


def blank_first_hit(frames, labels, thresholds):
    symbols, incoming, _, ends = graph(labels)
    output = {}
    for limit in thresholds:
        candidates = [{(0, "below"): 0}, *({} for _ in symbols[1:])]
        for row in frames:
            new = [{} for _ in symbols]
            for state, symbol in enumerate(symbols):
                for pred in incoming[state]:
                    for (run, hit), weight in candidates[pred].items():
                        if hit != "below" or symbol:
                            key = 0, hit
                        else:
                            count = run + 1
                            key = (0, blank_region(state, len(symbols))) if count == limit else (count, "below")
                        add_to(new[state], key, weight + row[symbol])
            candidates = new
        counts = {}
        for state in ends:
            for (_, hit), weight in candidates[state].items():
                add_to(counts, hit, weight)
        output[limit] = normalized(counts, sumlogs(counts.values()))
    return output


def brute_pair(paths, terms):
    records = {i: {} for i in range(len(terms))}
    for blocks, mass in paths:
        starts = []
        frame = 0
        for symbol, count in blocks:
            if symbol:
                starts.append(frame)
            frame += count
        for i, (a, lo_a, hi_a, b, lo_b, hi_b) in enumerate(terms):
            key = int(lo_a <= starts[a] < hi_a) | 2 * (lo_b <= starts[b] < hi_b)
            add_to(records[i], key, mass)
    return {i: normalized(counts, sumlogs(counts.values())) for i, counts in records.items()}


def onset_tables(frames, labels, terms):
    symbols, incoming, _, ends = graph(labels)
    output = {}
    for i, (a, lo_a, hi_a, b, lo_b, hi_b) in enumerate(terms):
        state_a, state_b = a * 2 + 1, b * 2 + 1
        candidates = [{0: 0}, *({} for _ in symbols[1:])]
        for frame, row in enumerate(frames):
            new = [{} for _ in symbols]
            for state, symbol in enumerate(symbols):
                first_hit = int(state == state_a and lo_a <= frame < hi_a)
                second_hit = 2 * (state == state_b and lo_b <= frame < hi_b)
                for pred in incoming[state]:
                    added = 0 if pred == state else first_hit | second_hit
                    for mask, weight in candidates[pred].items():
                        add_to(new[state], mask | added, weight + row[symbol])
            candidates = new
        counts = {}
        for state in ends:
            for mask, weight in candidates[state].items():
                add_to(counts, mask, weight)
        output[i] = normalized(counts, sumlogs(counts.values()))
    return output


def brute_duration(paths, labels):
    records = {i: {} for i in range(len(labels))}
    for blocks, mass in paths:
        for i, duration in enumerate(count for symbol, count in blocks if symbol):
            add_to(records[i], duration, mass)
    return {i: normalized(counts, sumlogs(counts.values())) for i, counts in records.items()}


def duration_intervals(frames, labels):
    n = len(frames)
    symbols, incoming, following, ends = graph(labels)
    if not n:
        return {i: None for i in range(len(labels))}

    initial = [0] + [ZERO] * (len(symbols) - 1)
    alpha = [initial]
    for row in frames:
        alpha.append([row[symbol] + sumlogs(alpha[-1][p] for p in incoming[state])
                      for state, symbol in enumerate(symbols)])
    total = sumlogs(alpha[-1][state] for state in ends)
    if total == ZERO:
        return {i: None for i in range(len(labels))}

    suffix = [[ZERO] * len(symbols) for _ in frames]
    for state in ends:
        suffix[-1][state] = 0
    for stop in range(n - 2, -1, -1):
        suffix[stop] = [sumlogs(frames[stop + 1][symbols[q]] + suffix[stop + 1][q] for q in following[state])
                        for state in range(len(symbols))]

    output = {}
    for occurrence, symbol in enumerate(labels):
        state = 2 * occurrence + 1
        entry = [sumlogs(alpha[t][p] for p in incoming[state] if p != state) for t in range(n)]
        exit_at = [
            sumlogs(frames[t + 1][symbols[q]] + suffix[t + 1][q] for q in following[state] if q != state)
            for t in range(n - 1)
        ] + [0 if state in ends else ZERO]
        counts = {}
        for start, prefix in enumerate(entry):
            if prefix == ZERO:
                continue
            run = 0
            for stop in range(start, n):
                run += frames[stop][symbol]
                if exit_at[stop] != ZERO:
                    add_to(counts, stop - start + 1, prefix + run + exit_at[stop])
        output[occurrence] = normalized(counts, total)
    return output


def check_same(expected, result):
    assert expected.keys() == result.keys(), (expected, result)
    maximum = 0.0
    for item, oracle in expected.items():
        app = result[item]
        if oracle is None:
            assert app is None, app
            continue
        assert oracle.keys() == app.keys(), (oracle, app)
        for key in oracle:
            maximum = max(maximum, abs(oracle[key] - app[key]))
    assert maximum <= 1e-10, maximum
    return maximum


def examples(audit):
    for line in (audit / "statistical-baseline.jsonl").read_text().splitlines():
        item = json.loads(line)
        for row in item["inputs"]:
            frames = shift(row["frames"])
            labels = tuple(row["labels"])
            paths = list(brute(frames, labels))
            if item["slot"] == "G04":
                thresholds = (1, 2, 3, 4, 5, 9)
                oracle = brute_blanks(paths, thresholds)
                observed = blank_first_hit(frames, labels, thresholds)
            elif item["slot"] == "G06":
                terms = [(0, 0, 1, 1, 0, 3), (0, 1, 5, 1, 0, 3),
                         (1, 0, 3, 0, 0, 1), (0, 0, 3, 0, 2, 5)]
                oracle = brute_pair(paths, terms)
                observed = onset_tables(frames, labels, terms)
            else:
                oracle = brute_duration(paths, labels)
                observed = duration_intervals(frames, labels)
            error = check_same(oracle, observed)
            print(json.dumps({"slot": item["slot"], "id": row["id"],
                              "paths": len(paths), "log_mass": observed, "max_error": error}))


def random_check():
    rng = random.Random(2181)
    worst = dict.fromkeys(("G04", "G06", "F05"), 0.0)
    for sample in range(125):
        length = rng.randrange(9)
        vocab = rng.choice((2, 3))
        labels = tuple(rng.randrange(1, vocab) for _ in range(rng.randrange(4)))
        score_range = rng.choice((3, 42, 1000))
        frames = shift([tuple(rng.randint(-score_range, score_range) for _ in range(vocab))
                        for _ in range(length)])
        paths = list(brute(frames, labels))
        thresholds = (1, 2, 3, 5, 7, 9)
        pairs = [(0, 0, length // 2, 1, length // 4, length),
                 (0, length // 2, length, 0, 0, length // 2)] if len(labels) >= 2 else []
        checking = [
            ("G04", brute_blanks(paths, thresholds), blank_first_hit(frames, labels, thresholds)),
            ("G06", brute_pair(paths, pairs), onset_tables(frames, labels, pairs)),
            ("F05", brute_duration(paths, labels), duration_intervals(frames, labels)),
        ]
        for slot, oracle, observed in checking:
            worst[slot] = max(worst[slot], check_same(oracle, observed))
    print(json.dumps({"round": "seeded_oracle_matrix", "samples": 125, "max_error": worst}))


def bench():
    rng = random.Random(481)
    workload = []
    for sample in range(24):
        length = 224 + 8 * (sample % 5)
        labels = tuple(rng.randrange(1, 5) for _ in range(18))
        frames = shift([tuple(rng.uniform(-4, 4) for _ in range(5)) for _ in range(length)])
        terms = [(a, t, t + 16, a + 1, t + 8, t + 40)
                 for a, t in zip(range(0, 16, 2), (31, 49, 65, 94, 119, 132, 153, 171))]
        workload.append((frames, labels, terms))
    variants = [
        ("G04", lambda f, l, q: blank_first_hit(f, l, (2, 4, 8, 16))),
        ("G06", lambda f, l, q: onset_tables(f, l, q)),
        ("F05", lambda f, l, q: duration_intervals(f, l)),
    ]
    for slot, execute in variants:
        rounds = []
        checksum = None
        for _ in range(5):
            start = time.perf_counter()
            result = [execute(f, l, q) for f, l, q in workload]
            rounds.append(time.perf_counter() - start)
            hits = sum(sum(len(values) for values in item.values()) for item in result)
            assert checksum is None or hits == checksum
            checksum = hits
        print(json.dumps({"slot": slot, "samples": len(workload), "T": [224, 256],
                          "L": 18, "V": 5, "median_s": statistics.median(rounds),
                          "seconds": rounds, "cells": checksum}), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("small", "bench"))
    args = parser.parse_args()
    if args.mode == "small":
        examples(Path(__file__).resolve().parent)
        random_check()
    else:
        bench()


if __name__ == "__main__":
    main()
