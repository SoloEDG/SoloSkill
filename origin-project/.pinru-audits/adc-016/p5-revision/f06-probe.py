"""Audit-only feature-06 probes. Pass the unpacked adc-016 baseline directory."""
import argparse
from bisect import bisect_left
from fractions import Fraction
from itertools import product
import json
import math
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time

ALPHA = 0.05
BAD = math.log(0.5)
GOOD = math.log(1.5)
THRESHOLD = -math.log(ALPHA)


def exact_tail(n, wins):
    return Fraction(sum(math.comb(n, w) for w in range(wins, n + 1)), 1 << n)


def baseline(root):
    fixture = []
    for i in range(16):
        fixture.append(dict(type="impression", id=f"s{i}", entity="e", time=1,
                            seen=1, group="trial", cohort="trial", score=0.25,
                            other_score=0.75))
        label = int(i % 2 == 0)
        fixture.append(dict(type="label", id=f"l{i}", sample=f"s{i}", time=2,
                            seen=3 if label else 9, label=label, settled=True))
    wire = "".join(json.dumps(e) + "\n" for e in reversed(fixture)).encode()
    result = {}
    for cutoff in (3, 9):
        reports = []
        for replacement in (None, 0.75):
            data = wire
            if replacement is not None:
                data = wire.replace(b'"score": 0.25', b'"score": 0.75')
            run = subprocess.run([sys.executable, "-m", "feedback", "metrics", "--cutoff",
                                  str(cutoff), "--chunk", "7"], cwd=root, input=data,
                                 check=True, capture_output=True)
            reports.append(json.loads(run.stdout))
        result[cutoff] = reports
    assert [r["brier"] for r in result[3]] == [0.5625, 0.0625]
    assert [r["brier"] for r in result[9]] == [0.3125, 0.3125]
    provisional = [
        dict(type="impression", id="s", entity="e", time=1, seen=1,
             group="trial", cohort="trial", score=0.75),
        dict(type="label", id="provisional", sample="s", time=2, seen=2, label=1, settled=False),
        dict(type="label", id="final", sample="s", time=2, seen=5, label=0, settled=True),
    ]
    wire = "".join(json.dumps(e) + "\n" for e in reversed(provisional)).encode()
    provisional_results = []
    for cutoff in (2, 5):
        run = subprocess.run([sys.executable, "-m", "feedback", "metrics", "--cutoff",
                              str(cutoff), "--chunk", "1"], cwd=root, input=wire,
                             check=True, capture_output=True)
        provisional_results.append(json.loads(run.stdout))
    assert [r["brier"] for r in provisional_results] == [0.0625, 0.5625]
    result["provisional_as_final"] = provisional_results
    return result


def exact_oracles():
    n = 16
    k = next(k for k in range(n + 1) if Fraction(3, 2) ** k >= 20)
    reveal_false = exact_tail(n, k)
    null_fixed = exact_tail(n, k + 5)
    assert reveal_false > Fraction(1, 2)
    # A fixed-time p-value is exact at a fixed n. Absorbing states track the
    # probability of ever hitting p <= alpha when the analyst peeks repeatedly.
    states = {0: 1}
    for n in range(1, 65):
        next_states = {}
        for wins, count in states.items():
            for following in (wins, wins + 1):
                if exact_tail(n, following) > Fraction(1, 20):
                    next_states[following] = next_states.get(following, 0) + count
        states = next_states
    peek_false = 1 - Fraction(sum(states.values()), 1 << 64)
    assert peek_false > Fraction(1, 20)
    # Enumerate all completions of every partial prefix.
    checks = 0
    for partial in product((0, 1, None), repeat=7):
        pending = partial.count(None)
        exact_worst = [None] * len(partial)
        for completion in product((0, 1), repeat=pending):
            replacements = iter(completion)
            capital = Fraction(1)
            wins = 0
            for i, value in enumerate(partial):
                vote = next(replacements) if value is None else value
                capital *= Fraction(3 if vote else 1, 2)
                wins += vote
                state = (capital, exact_tail(i + 1, wins))
                previous = exact_worst[i]
                if previous is None:
                    exact_worst[i] = state
                else:
                    exact_worst[i] = (min(previous[0], state[0]), max(previous[1], state[1]))
        wins = 0
        for i, vote in enumerate(partial):
            wins += vote == 1
            assert exact_worst[i] == (Fraction(3 ** wins, 2 ** (i + 1)),
                                      exact_tail(i + 1, wins))
            checks += 1
    assert null_fixed <= Fraction(1,20)
    return dict(first_reveal_e_threshold=k, delay_induced_false_alert=str(reveal_false),
                exact_fixed_n_example=str(null_fixed), repeated_fixed_time_false_alert=float(peek_false),
                repeated_fixed_time_probability=str(peek_false), partial_prefix_checks=checks)


class PrefixCapital:
    """Any registered prefix can certify if even all unknowns losing still crosses."""

    def __init__(self, count):
        self.size = 1 << (count - 1).bit_length()
        self.roundoff_guard = count * 1e-13
        self.total = [0.0] * (2 * self.size)
        self.peak = [0.0] * (2 * self.size)
        for i in range(self.size, self.size + count):
            self.total[i] = BAD
        for i in range(self.size - 1, 0, -1):
            self.merge(i)

    def merge(self, i):
        left = i * 2
        self.total[i] = self.total[left] + self.total[left + 1]
        self.peak[i] = max(self.peak[left], self.total[left] + self.peak[left + 1])

    def win(self, position):
        i = self.size + position
        self.total[i] = self.peak[i] = GOOD
        while i > 1:
            i //= 2
            self.merge(i)

    def alert(self):
        return self.peak[1] >= THRESHOLD + self.roundoff_guard


class PlannedTests:
    """Independent fixed-prefix upper p bounds with a summable global error allotment."""

    def __init__(self, count, first=64):
        self.sizes = []
        while first < count:
            self.sizes.append(first)
            first *= 2
        self.sizes.append(count)
        self.wins = [0] * len(self.sizes)
        self.delta_bounds = [math.sqrt(n * math.log(j * (j + 1) / ALPHA) / 2)
                             for j, n in enumerate(self.sizes, start=1)]

    def win(self, position):
        for j in range(bisect_left(self.sizes, position + 1), len(self.sizes)):
            self.wins[j] += 1

    def alert(self):
        return any(w - n / 2 >= slack + 1e-9
                   for w, n, slack in zip(self.wins, self.sizes, self.delta_bounds))


def sweep(count, reports, feedback, method):
    monitor = method(count)
    first = None
    states = [None] * count
    settled = 0
    wins = 0
    pos = 0
    out = []
    # Inputs are already parsed. A historical report at time t includes all
    # final events seen at t and can be requested in any order.
    ordered = sorted(feedback)
    cuts = sorted(enumerate(reports), key=lambda item: item[1])
    for index, cutoff in cuts:
        while pos < len(ordered) and ordered[pos][0] <= cutoff:
            seen, sample, candidate, final = ordered[pos]
            pos += 1
            if final:
                previous = states[sample]
                if previous is not None and previous != candidate:
                    raise ValueError("conflicting final label")
                if previous is None:
                    states[sample] = candidate
                    settled += 1
                    if candidate:
                        wins += 1
                        monitor.win(sample)
            finish_bucket = pos == len(ordered) or ordered[pos][0] != seen
            if first is None and finish_bucket and monitor.alert():
                first = seen
        out.append((index, (settled, wins, count - settled, first)))
    return [value for _, value in sorted(out)]


def brute_trace(count, reports, feedback, method):
    out = []
    for c in reports:
        eligible = sorted({(t, index, vote) for t, index, vote, final in feedback
                           if final and t <= c})
        first = None
        known = {}
        for distinct in sorted({t for t, _, _ in eligible}):
            for t, index, candidate in eligible:
                if t == distinct:
                    if index in known and known[index] != candidate:
                        raise ValueError("conflicting final label")
                    known[index] = candidate
            if first is None:
                if method is PrefixCapital:
                    alert = any(Fraction(3 ** sum(known.get(j, 0) for j in range(end)), 2 ** end) >= 20
                                for end in range(1, count + 1))
                else:
                    monitor = PlannedTests(count)
                    alert = any(sum(known.get(j, 0) for j in range(n)) - n/2 >= slack
                                for n, slack in zip(monitor.sizes, monitor.delta_bounds))
                if alert:
                    first = distinct
        out.append((len(known), sum(known.values()), count - len(known), first))
    return out


def stream_witness():
    # A provisional win for the first sample must not become evidence. There are
    # 56 settled wins among the first 64 and eight pending including the first.
    feedback = [(1, 0, 1, False), (4, 0, 0, False)] + [(5, j, 1, True) for j in range(8, 64)]
    feedback += [(5, 8, 1, True), (8, 0, 0, True),
                 (8, 3, 0, True), (11, 8, 1, True)]
    reports = [10, 4, 8, 5, 4, 1, 11]
    rng = random.Random(16)
    rng.shuffle(feedback)
    output = {}
    for method in (PrefixCapital, PlannedTests):
        actual = sweep(64, reports, feedback, method)
        expected = brute_trace(64, reports, feedback, method)
        assert actual == expected
        assert actual[1] == (0, 0, 64, None)
        assert actual[3] == (56, 56, 8, 5)
        assert actual[0] == (58, 56, 6, 5)
        assert sweep(64, [5], [*feedback, (12, 8, 0, True)], method) == [actual[3]]
        try:
            sweep(64, [12], [*feedback, (12, 8, 0, True)], method)
        except ValueError:
            pass
        else:
            raise AssertionError("final conflict accepted")
        output[method.__name__] = actual
    eight_early = [(1, i, 1, True) for i in range(8)]
    assert sweep(64, [1], eight_early, PrefixCapital)[0][-1] == 1
    assert sweep(64, [1], eight_early, PlannedTests)[0][-1] is None
    backwards = [(1, i, i >= 21, True) for i in range(64)]
    assert sweep(64, [1], backwards, PrefixCapital)[0][-1] is None
    assert sweep(64, [1], backwards, PlannedTests)[0][-1] == 1
    output["different_valid_power_regions"] = {
        "eight_early_wins": "only PrefixCapital alerts",
        "twenty_one_losses_then_forty_three_wins": "only PlannedTests alerts",
    }
    return output


def workload():
    rng = random.Random(1606)
    count = 24000
    reports = [rng.randrange(1, 8193) for _ in range(1024)]
    reports[-1] = 8192
    feedback = []
    for i in range(count):
        wins = rng.randrange(8) < 5
        if i < 64:
            wins = True
            t = 60 if i > 7 else rng.randrange(3000, 8000)
        else:
            t = rng.randrange(60, 3000) if wins else rng.randrange(3400, 8192)
        feedback.extend(((t // 2, i, not wins, False), (t, i, wins, True)))
        if i % 9 == 0:
            feedback.append((t, i, wins, True))
    rng.shuffle(feedback)
    scores = [(f"sample-{i:08}", 0.25 if i % 2 else 0.75, 0.75 if i % 2 else 0.25)
              for i in range(count)]
    named_feedback = [(t, scores[i][0], bool(i % 2) == win, final)
                      for t, i, win, final in feedback]
    return scores, reports, named_feedback


def replay_scores(scores, reports, feedback, method):
    registered = {sample: (i, (new > old)) for i, (sample, old, new) in enumerate(scores)}
    paired = []
    for t, sample, label, final in feedback:
        i, new_higher = registered[sample]
        paired.append((t, i, new_higher == label, final))
    return sweep(len(scores), reports, paired, method)


def bench():
    scores, reports, feedback = workload()
    count = len(scores)
    output = {}
    for method in (PrefixCapital, PlannedTests):
        actual = replay_scores(scores, reports, feedback, method)
        times = []
        for _ in range(7):
            start = time.perf_counter_ns()
            got = replay_scores(scores, reports, feedback, method)
            times.append(time.perf_counter_ns() - start)
            assert got == actual
        assert actual[-1][0] == count and actual[-1][2] == 0
        assert actual[-1][3] == 60
        output[method.__name__] = dict(raw_ns=times, median_ms=statistics.median(times)/1e6)
    return dict(count=count, reports=len(reports), feedback=len(feedback), timing=output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("--stage", choices=("baseline", "oracle", "bench", "all"), default="all")
    args = parser.parse_args()
    result = {}
    if args.stage in {"all", "baseline"}:
        result["baseline"] = baseline(args.baseline)
    if args.stage in {"all", "oracle"}:
        result["exact"] = exact_oracles()
        result["stream"] = stream_witness()
    if args.stage in {"all", "bench"}:
        result["bench"] = bench()
    print(json.dumps(result, indent=2))
