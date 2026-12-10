"""Audit prototypes for repeated feature rows, independent of the supplied baseline."""
import argparse
import json
import math
import resource
import time

NEG = float("-inf")
LABELS = (1, 1, 2)
PARAMS = ((0.0, 0.25, -0.125), (0.0, -0.5, 0.25), (0.0, 0.125, 0.375))
RUNS = ((1, (0.375, 1.0)), (9, (1.0, -0.125)), (2, (0.75, 0.25)))
STATES = (0, 1, 0, 1, 0, 2, 0)
PATHS = [[i for i in range(len(STATES)) if i == j or i == j - 1
          or (i == j - 2 and STATES[j] and STATES[j] != STATES[i])]
         for j in range(len(STATES))]
ZERO = (NEG, (0.,) * 9)


def mix(items):
    items = [x for x in items if x[0] != NEG]
    if not items:
        return ZERO
    top = max(v for v, _ in items)
    factors = [math.exp(v - top) for v, _ in items]
    total = sum(factors)
    gradient = tuple(sum(w * x[1][p] for w, x in zip(factors, items)) / total
                     for p in range(9))
    return top + math.log(total), gradient


def extend(a, b):
    if a[0] == NEG or b[0] == NEG:
        return ZERO
    return a[0] + b[0], tuple(x + y for x, y in zip(a[1], b[1]))


def edge(features):
    features = (1.0, *features)
    scores = tuple(sum(a*b for a, b in zip(row, features)) for row in PARAMS)
    norm = math.log(sum(math.exp(s) for s in scores))
    p = tuple(math.exp(s - norm) for s in scores)
    return tuple((s - norm, tuple(((i == j) - p[j]) * f
                                  for j in range(3) for f in features))
                 for i, s in enumerate(scores))


def rolling(runs):
    """Per-frame conditional signed sensitivities. No expanded allocation."""
    state = [(0., ZERO[1])] + [ZERO] * (len(STATES) - 1)
    for count, row in runs:
        edges = edge(row)
        for _ in range(count):
            state = [extend(mix(state[i] for i in inc), edges[symbol])
                     for inc, symbol in zip(PATHS, STATES)]
    return mix(state[-2:])


def multiply(a, b):
    n = len(STATES)
    return [[mix(extend(a[i][k], b[k][j]) for k in range(n)) for j in range(n)]
            for i in range(n)]


def power(runs):
    """Compose weighted interval operators and keyed block sensitivities."""
    n = len(STATES)
    state = [(0., ZERO[1])] + [ZERO] * (n - 1)
    for count, features in runs:
        e = edge(features)
        matrix = [[e[STATES[j]] if i in PATHS[j] else ZERO for j in range(n)]
                  for i in range(n)]
        while count:
            if count & 1:
                state = [mix(extend(state[i], matrix[i][j]) for i in range(n))
                         for j in range(n)]
            count >>= 1
            if count:
                matrix = multiply(matrix, matrix)
    return mix(state[-2:])


def brute(runs):
    import itertools
    rows = [edge(row) for count, row in runs for _ in range(count)]
    candidates = []
    for path in itertools.product(range(3), repeat=len(rows)):
        folded = tuple(s for i, s in enumerate(path) if s and (not i or s != path[i-1]))
        if folded == LABELS:
            accum = (0., ZERO[1])
            for e, s in zip(rows, path):
                accum = extend(accum, e[s])
            candidates.append(accum)
    return mix(candidates)


def parse(chunks):
    identities = []
    leftover = bytearray()
    runs = []
    for chunk in chunks:
        for b in chunk:
            if b != 10:
                leftover.append(b)
                continue
            record = json.loads(leftover)
            leftover.clear()
            if set(record) == {"id", "labels"} and not (identities or runs):
                if tuple(record["labels"]) != LABELS:
                    raise ValueError("labels")
                identities.append(record["id"])
            elif set(record) == {"n", "x"} and identities:
                n, x = record["n"], record["x"]
                if type(n) != int or n <= 0 or len(x) != 2 or not all(map(math.isfinite, x)):
                    raise ValueError("run")
                runs.append((n, x))
            elif record == {"done": True} and identities and runs:
                yield identities.pop(), tuple(runs)
                runs = []
            else:
                raise ValueError("record")
    if leftover or runs or identities:
        raise ValueError("truncated")


def packet(runs):
    records = [{"id": "样本", "labels": LABELS}]
    records += [{"n": n, "x": x} for n, x in runs]
    records += [{"done": True}]
    return b"".join((json.dumps(r, ensure_ascii=False)+"\n").encode() for r in records)


def probe():
    # This one run spans the repeated-label separation. Simulated dedup loses it.
    tiny = ((1, (0.375, 1.0)), (3, (1.0, -0.125)), (2, (0.75, 0.25)))
    expected = brute(tiny)
    assert math.isclose(rolling(tiny)[0], expected[0], abs_tol=1e-13)
    assert math.isclose(power(tiny)[0], expected[0], abs_tol=1e-13)
    assert max(abs(x-y) for route in (rolling(tiny),power(tiny))
               for x,y in zip(route[1],expected[1])) < 1e-13
    dedup = tuple((1, row) for _, row in tiny)
    assert power(dedup)[0] == NEG
    wire = packet(tiny)
    for split in range(len(wire) + 1):
        assert power(list(parse([wire[:split], wire[split:]]))[0][1]) == power(tiny)
    for cut in range(1, len(wire)):
        try:
            assert not list(parse([wire[:cut]]))
        except ValueError:
            pass
    print(json.dumps(dict(exhaustive=expected, one_occurrence_loss="unreachable",
                          cuts=len(wire)-1, splits=len(wire)+1)))


def bench(route, repeat):
    runs = ((1, RUNS[0][1]), (repeat, RUNS[1][1]), (2, RUNS[2][1]))
    start = time.perf_counter()
    if route == "rolling":
        result = rolling(runs)
    elif route == "power":
        result = power(runs)
    else:
        expanded = [(float(x[0]), float(x[1])) for n, x in runs for _ in range(n)]
        result = rolling([(1, x) for x in expanded])
    print(json.dumps(dict(route=route, repeat=repeat, seconds=time.perf_counter()-start,
                          rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                          result=result)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("route", choices=["probe", "rolling", "power", "expanded"])
    parser.add_argument("repeat", nargs="?", type=int, default=32000)
    args = parser.parse_args()
    if args.route == "probe":
        probe()
    else:
        bench(args.route, args.repeat)
