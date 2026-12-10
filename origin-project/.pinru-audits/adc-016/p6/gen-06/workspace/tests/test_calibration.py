import json
import math
from fractions import Fraction
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from feedback.events import encode
from feedback.metrics import DEFAULT_BIN_EDGES, compare_calibration, evaluate
from feedback.replay import Row
from feedback.workload import example


def row(cohort, score, label):
    return Row("sample", "entity", 0, "group", cohort, score, None, label, None)


class CalibrationTests(unittest.TestCase):
    def test_traffic_shift_changes_brier_not_calibration(self):
        east, west = row("east", 0.25, 0), row("west", 0.25, 1)
        first = [east] * 9 + [west]
        second = [east] + [west] * 9
        self.assertAlmostEqual(evaluate(first, [0.25] * 10)["brier"], 0.1125)
        self.assertAlmostEqual(evaluate(second, [0.25] * 10)["brier"], 0.5125)

        report = compare_calibration([first], [second], {"east": 6, "west": 4})
        period = report["bins"][2]
        self.assertAlmostEqual(period["first"]["mean_score"], 0.25)
        self.assertAlmostEqual(period["first"]["positive_rate"], 0.4)
        self.assertAlmostEqual(period["first"]["gap"], -0.15)
        self.assertEqual(period["first"], period["second"])
        self.assertEqual(period["delta"], 0)

    def test_within_bin_drift_partial_and_disjoint_support(self):
        first = [row("east", 0.1, 0), row("west", 0.2, 1), row("east", 0.5, 1),
                 row("west", 0.6, 0), row("west", 0.7, None), row("east", 0.9, 1)]
        second = [row("east", 0.2, 1), row("west", 0.3, 1), row("east", 0.5, 0),
                  row("west", 0.9, 1), row("unknown", 0.5, 0), row("zero", 0.7, 1)]
        bins = compare_calibration([first], [second], {"east": 3, "west": 1, "zero": 0},
                                   bin_edges=[0, 0.4, 0.8, 0.95, 1])["bins"]
        complete, partial, disjoint, empty = bins
        self.assertAlmostEqual(complete["first"]["mean_score"], 0.125)
        self.assertAlmostEqual(complete["first"]["gap"], -0.125)
        self.assertAlmostEqual(complete["second"]["mean_score"], 0.225)
        self.assertAlmostEqual(complete["second"]["positive_rate"], 1)
        self.assertAlmostEqual(complete["second"]["gap"], -0.775)
        self.assertAlmostEqual(complete["delta"], -0.65)
        self.assertAlmostEqual(partial["first"]["gap"], -0.225)
        self.assertEqual(partial["second"], {"coverage": 0.75, "missing_cohorts": ["west"],
                                             "mean_score": None, "positive_rate": None, "gap": None})
        self.assertIsNone(partial["delta"])
        self.assertEqual(disjoint["first"]["missing_cohorts"], ["west"])
        self.assertEqual(disjoint["first"]["coverage"], 0.75)
        self.assertEqual(disjoint["second"]["missing_cohorts"], ["east"])
        self.assertEqual(disjoint["second"]["coverage"], 0.25)
        self.assertIsNone(disjoint["delta"])
        self.assertEqual(empty["first"], empty["second"])
        self.assertEqual(empty["first"]["missing_cohorts"], ["east", "west"])
        self.assertEqual(empty["first"]["coverage"], 0)
        self.assertIsNone(empty["delta"])

    def test_default_edges_and_adjacent_floats(self):
        for edge_index, edge in enumerate(DEFAULT_BIN_EDGES):
            expected = min(edge_index, 9)
            scores_and_bins = [(edge, expected)]
            if edge_index > 0:
                scores_and_bins.append((math.nextafter(edge, 0), edge_index - 1))
            if edge_index < 10:
                scores_and_bins.append((math.nextafter(edge, 1), expected))
            for score, bin_index in scores_and_bins:
                with self.subTest(score=score, bin_index=bin_index):
                    batches = [[row("east", score, 0)]]
                    bins = compare_calibration(batches, batches, {"east": 1})["bins"]
                    self.assertEqual([index for index, item in enumerate(bins) if item["delta"] is not None],
                                     [bin_index])
                    self.assertEqual(bins[bin_index]["first"]["mean_score"], score)
                    self.assertEqual(bins[bin_index]["upper_inclusive"], bin_index == 9)

    def test_batching_and_replication_match_fraction_oracle(self):
        rng = random.Random(16)
        weights = {"east": 3, "west": 2}
        periods = [[row(cohort, rng.random(), rng.randrange(2))
                    for cohort, count in counts for _ in range(count)]
                   for counts in ((('east', 213), ('west', 101)), (('east', 179), ('west', 301)))]
        first, second = periods
        expected = compare_calibration([first], [second], weights)
        replicated = first + [item for item in first if item.cohort == "east"] * 6
        rng.shuffle(replicated)
        rng.shuffle(second)
        batched = compare_calibration((iter(replicated[start:start + 19]) for start in range(0, len(replicated), 19)),
                                      (iter([item]) for item in second), weights)
        self.assertEqual(batched, expected)

        for item in expected["bins"]:
            gaps = []
            for name, period in zip(("first", "second"), periods):
                mean_score = positive_rate = Fraction(0)
                for cohort, weight in weights.items():
                    cell = [entry for entry in period if entry.cohort == cohort
                            and item["lower"] <= entry.score < item["upper"]]
                    share_per_row = Fraction(weight, sum(weights.values()) * len(cell))
                    mean_score += sum(Fraction(entry.score) for entry in cell) * share_per_row
                    positive_rate += sum(entry.label for entry in cell) * share_per_row
                self.assertAlmostEqual(item[name]["mean_score"], float(mean_score), places=15)
                self.assertAlmostEqual(item[name]["positive_rate"], float(positive_rate), places=15)
                gaps.append(mean_score - positive_rate)
            self.assertAlmostEqual(item["delta"], float(gaps[1] - gaps[0]), places=15)

    def test_invalid_configuration_and_contributing_observations(self):
        for weights in ([], {}, {"east": 0}, {"east": -1}, {"east": math.inf},
                        {"east": math.nan}, {"east": True}, {"east": "1"}, {"": 1}):
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                compare_calibration([], [], weights)
        for edges in (None, [], [0, 0.5], [0.5, 1], [0, 0, 1], [0, 0.7, 0.3, 1],
                      [0, math.nan, 1], [0, "0.5", 1]):
            with self.subTest(edges=edges), self.assertRaises(ValueError):
                compare_calibration([], [], {"east": 1}, bin_edges=edges)
        for score, label in ((math.inf, 0), (math.nan, 0), (-0.1, 1), (1.1, 1), (0.1, 2)):
            with self.subTest(score=score, label=label), self.assertRaises(ValueError):
                compare_calibration([[row("east", score, label)]], [], {"east": 1})
        report = compare_calibration([], [], {"east": 1e308, "west": 1e308})
        self.assertEqual(report["target_shares"], {"east": 0.5, "west": 0.5})

    def test_cli_two_cutoffs_and_chunking(self):
        with TemporaryDirectory() as directory:
            first = Path(directory) / "first.ndjson"
            second = Path(directory) / "second.ndjson"
            first.write_bytes(encode(example()))
            second.write_bytes(encode(example() + [example()[0]]))
            command = [sys.executable, "-m", "feedback", "calibration", str(first), str(second),
                       "--first-cutoff", "20", "--second-cutoff", "40", "--chunk", "1",
                       "--target-weights", '{"east": 3, "west": 1}', "--bin-edges", "[0, 0.9, 1]"]
            result = subprocess.run(command, text=True, capture_output=True, check=True)
            complete, partial = json.loads(result.stdout)["bins"]
            self.assertEqual(complete["delta"], 0)
            self.assertEqual(partial["first"]["coverage"], 0)
            self.assertEqual(partial["second"]["coverage"], 0.75)
            self.assertEqual(partial["second"]["missing_cohorts"], ["west"])
            second.write_bytes(encode(example())[:-1])
            result = subprocess.run(command, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("truncated record at byte", result.stderr)
            self.assertEqual(result.stdout, "")
