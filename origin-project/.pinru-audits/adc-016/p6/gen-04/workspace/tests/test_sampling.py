import itertools
import os
import random
import subprocess
import unittest
from collections import Counter
from fractions import Fraction


NATIVE = os.getenv("FEEDBACK_NATIVE", "build/feedback-native")


def wire_parts(shards, limit, positives=(), exposure=42, seed=16):
    count = sum(map(len, shards))
    yield f"{count} {limit} {exposure} {seed} {len(positives)}\n".encode()
    yield (" ".join(map(str, positives)) + "\n").encode()
    for shard in shards:
        yield "".join(f"{identity} {weight} {available}\n" for identity, weight, available in shard).encode()


class SamplingTests(unittest.TestCase):
    def run_sample(self, candidates, limit, **kwargs):
        return subprocess.run([NATIVE, "sample"], input=b"".join(wire_parts([candidates], limit, **kwargs)),
                              check=True, capture_output=True, timeout=10).stdout

    def assert_probabilities(self, output, eligible, size):
        eligible = {identity: Fraction(float(weight)) for identity, weight in eligible.items()}
        total = sum(eligible.values())
        lines = output.splitlines()
        self.assertEqual(len(lines), size)
        for line in lines:
            identity, probability = line.split()
            identity = int(identity)
            self.assertIn(identity, eligible)
            weight = eligible.pop(identity)
            self.assertLess(abs(Fraction(probability.decode()) / (weight / total) - 1), 1e-15)
            total -= weight

    def test_exclusions_and_duplicate_replays(self):
        eligible = [(0, 1, 1), (7, 2.5, 1), (2**64 - 1, 5.5, 1)]
        mixed = eligible + [(7, "2.50", 1), (0, 1, 1), (8, 1000, 1), (9, 1000, 1),
                            (10, 2, 0), (11, 100, 1), (11, 100, 0), (12, 0, 1)]
        output = self.run_sample(mixed, 10, positives=(8, 9, 8, 300))
        self.assertEqual(output, self.run_sample(eligible, 10))
        self.assert_probabilities(output, {0: 1, 7: 2.5, 2**64 - 1: 5.5}, 3)

    def test_reordered_shards_and_prefixes(self):
        candidates = [(index, (index % 11 + 1) / 16, 1) for index in range(137)]
        replayed = candidates + candidates[40:85]
        expected = self.run_sample(candidates, 60)
        randomizer = random.Random(29)
        for shard_count, limit in ((2, 1), (7, 19), (11, 60), (192, 60)):
            randomizer.shuffle(replayed)
            shards = [replayed[offset::shard_count] for offset in range(shard_count)]
            with subprocess.Popen([NATIVE, "sample"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE) as process:
                for part in wire_parts(shards, limit):
                    process.stdin.write(part)
                    process.stdin.flush()
                process.stdin.close()
                process.stdin = None
                output, errors = process.communicate(timeout=10)
                self.assertEqual(process.returncode, 0, errors)
            self.assertEqual(output.splitlines(), expected.splitlines()[:limit])
        self.assertNotEqual(expected, self.run_sample(candidates, 60, exposure=42 + 2**32))
        self.assertNotEqual(expected, self.run_sample(candidates, 60, seed=16 + 2**32))

    def test_conflicts_invalidate_even_excluded_identities(self):
        for available, positives, limit in ((1, (), 10), (0, (), 10), (1, (99,), 10), (1, (), 0)):
            candidates = [(1, 10, 1), (99, 0, available), (99, 0.25, available)]
            for ordering in (candidates, candidates[::-1]):
                process = subprocess.run([NATIVE, "sample"],
                                         input=b"".join(wire_parts([ordering], limit, positives)),
                                         capture_output=True, timeout=10)
                self.assertEqual(process.returncode, 2)
                self.assertEqual(process.stdout, b"")
                self.assertIn(b"conflicting weights for candidate 99", process.stderr)

    def test_empty_singleton_and_zero_limit(self):
        self.assertEqual(self.run_sample([], 2**64 - 1), b"")
        self.assertEqual(self.run_sample([(1, 1, 1)], 0), b"")
        self.assertEqual(self.run_sample([(1, 0, 1), (2, 1, 0), (3, 1, 1)], 20, positives=(3,)), b"")
        self.assertEqual(self.run_sample([(7, 2.5, 1)], 2**64 - 1), b"7 1\n")

    def test_extreme_weights_survive_hotspot_removal(self):
        eligible = {1: "1.7976931348623157e308", 2: "1.7976931348623157e308",
                    3: "4.9406564584124654e-324", 4: "9.8813129168249309e-324",
                    5: "1.4821969375237396e-323"}
        output = self.run_sample([(identity, weight, 1) for identity, weight in eligible.items()], 10)
        self.assertEqual({int(line.split()[0]) for line in output.splitlines()[:2]}, {1, 2})
        self.assert_probabilities(output, eligible, 5)

    def test_invalid_requests_have_no_partial_output(self):
        header = b"2 4 99 16 0\n1 1 1\n"
        cases = [b"2 " + token + b" 1\n" for token in
                 (b"nan", b"inf", b"-0.1", b"1e309", b"1e-999", b"5e", b"0x1p0", b"--1")]
        cases += [b"2 1 2\n", b"2 1", b"2 1 1\nextra", b"18446744073709551616 1 1\n"]
        for tail in cases:
            with self.subTest(tail=tail):
                process = subprocess.run([NATIVE, "sample"], input=header + tail,
                                         capture_output=True, timeout=10)
                self.assertEqual(process.returncode, 2)
                self.assertEqual(process.stdout, b"")
                self.assertTrue(process.stderr)

    def test_weighted_order_distribution(self):
        weights = {1: 1, 2: 2, 3: 4}
        candidates = [(identity, weight, 1) for identity, weight in weights.items()]
        total = sum(weights.values())
        trials = 384
        observed = Counter()
        for seed in range(trials):
            output = self.run_sample(candidates, 2, seed=seed)
            observed[tuple(int(line.split()[0]) for line in output.splitlines())] += 1
        error = 0.0
        for first, second in itertools.permutations(weights, 2):
            expected = trials * (weights[first] / total) * (weights[second] / (total - weights[first]))
            error += (observed[first, second] - expected) ** 2 / expected
        self.assertLess(error, 30)


if __name__ == "__main__":
    unittest.main()
