import json
import math
import random
import subprocess
import sys
import unittest
from collections import defaultdict
from dataclasses import replace

from feedback.events import encode
from feedback.ranking import train_rank_shards, train_rank_step
from feedback.replay import Feature, Replay, Row
from feedback.training import Model, vector
from feedback.workload import example, generate


def candidate(sample, group, label, value, entity="same"):
    return Row(sample, entity, 10, group, "east", 0.5,
               Feature("feature-" + sample, 5, 5, value), label, None)


def reference_step(model, groups, rate):
    """Small-score dense oracle using probability-space loss and brute-force pairs."""
    keys = sorted({key for group in groups for row in group for key in vector(row)})
    terms = {key: [] for key in keys}
    losses, accuracies = [], []
    for group in groups:
        dense = [[vector(row).get(key, 0) for key in keys] for row in group]
        logits = [sum(model.weights.get(key, 0) * value for key, value in zip(keys, values))
                  for values in dense]
        masses = [math.exp(score) for score in logits]
        probabilities = [mass / sum(masses) for mass in masses]
        positive_indices = [index for index, row in enumerate(group) if row.label]
        losses.append(-sum(math.log(probabilities[index]) for index in positive_indices)
                      / len(positive_indices))
        pairs = [int(logits[index] > score) + 0.5 * int(logits[index] == score)
                 for index in positive_indices for score, row in zip(logits, group) if not row.label]
        if pairs:
            accuracies.append(sum(pairs) / len(pairs))
        for key, column in zip(keys, zip(*dense)):
            expected = sum(column[index] for index in positive_indices) / len(positive_indices)
            actual = sum(prob * value for prob, value in zip(probabilities, column))
            terms[key].append(actual - expected)
    for key in keys:
        gradient = sum(terms[key]) / len(groups)
        model.accumulation[key] = model.accumulation.get(key, 0) + gradient ** 2
        model.weights[key] = (model.weights.get(key, 0) - rate * gradient
                              / (math.sqrt(model.accumulation[key]) + 1e-8))
    model.step += 1
    return sum(losses) / len(groups), sum(accuracies) / len(accuracies)


class RankingTests(unittest.TestCase):
    def test_group_weight_and_uniform_positive_targets(self):
        first = [candidate("a", "pair", 1, 1), candidate("b", "pair", 0, 3)]
        second = [candidate("c", "multi", 1, 2), candidate("d", "multi", 1, 4),
                  candidate("e", "multi", 0, -6), candidate("f", "multi", 0, 4)]
        model = Model()
        result = train_rank_step(model, first + second, workers=7)
        expected_gradient = (1 - 2) / 2
        self.assertEqual(result["groups"], ["multi", "pair"])
        self.assertEqual(result["samples"], list("abcdef"))
        self.assertAlmostEqual(result["loss"], (math.log(2) + math.log(4)) / 2)
        self.assertEqual(result["pair_accuracy"], 0.5)
        self.assertEqual(result["comparable_groups"], 2)
        self.assertEqual(model.accumulation[1], expected_gradient ** 2)
        self.assertAlmostEqual(model.weights[1], -0.1 * expected_gradient / (0.5 + 1e-8))

    def test_shards_match_dense_oracle_across_steps(self):
        pair = [candidate("a", "pair", 1, 1, "a"), candidate("b", "pair", 0, 3, "b")]
        multi = [candidate("c", "multi", 1, 2, "c"), candidate("d", "multi", 1, 4, "a"),
                 candidate("e", "multi", 0, -6, "b"), candidate("f", "multi", 0, 4, "a")]
        all_positive = [candidate("g", "all-positive", 1, 0, "a"),
                        candidate("h", "all-positive", 1, 5, "c")]
        singleton = [candidate("i", "singleton", 1, 6, "b")]
        excluded = [candidate("j", "late", 1, 123, "excluded"),
                    candidate("k", "late", None, -123, "excluded"),
                    candidate("l", "all-negative", 0, 900, "excluded")]
        shards = [[pair[0], multi[0], *all_positive, excluded[0]],
                  [pair[1], *multi[2:], excluded[2]],
                  [], [multi[1], *singleton, excluded[1]], [], [], []]
        rows = [*pair, *multi, *all_positive, *singleton, *excluded]
        oracle, serial, sharded, parallel = [Model({0: 10, 1: -0.2}, {0: 0.9, 1: 0.2}, 4)
                                             for _ in range(4)]
        for _ in range(4):
            rate = 0.03
            loss, accuracy = reference_step(oracle, [pair, multi, all_positive, singleton], rate)
            expected = train_rank_step(serial, reversed(rows), rate=rate)
            self.assertEqual(expected, train_rank_shards(sharded, shards, rate=rate))
            self.assertEqual(expected, train_rank_shards(parallel, shards[::-1], rate=rate,
                                                         parallel=True))
            self.assertEqual(serial, sharded)
            self.assertEqual(serial, parallel)
            self.assertEqual(expected["groups"], ["all-positive", "multi", "pair", "singleton"])
            self.assertEqual(expected["samples"], list("abcdefghi"))
            self.assertEqual(expected["comparable_groups"], 2)
            self.assertAlmostEqual(expected["loss"], loss, places=13)
            self.assertAlmostEqual(expected["pair_accuracy"], accuracy, places=13)
            self.assertEqual(serial.step, oracle.step)
            for actual, wanted in ((serial.weights, oracle.weights),
                                   (serial.accumulation, oracle.accumulation)):
                self.assertEqual(actual.keys(), wanted.keys())
                for key in actual:
                    self.assertAlmostEqual(actual[key], wanted[key], places=13)

    def test_no_eligible_groups_leave_all_state_unchanged(self):
        model = Model({0: 2, 1: -4}, {0: 3, 1: 6}, 12)
        positive = candidate("a", "late", 1, 2)
        pending = candidate("b", "late", None, -4)
        negative = candidate("c", "negative", 0, 8)
        for shards in ([[], []], [[positive, negative], [], [pending]]):
            report = train_rank_shards(model, shards, parallel=True)
            self.assertEqual(report, {"step":12, "groups":[], "samples":[], "loss":None,
                                      "pair_accuracy":None, "comparable_groups":0})
            self.assertEqual(model, Model({0: 2, 1: -4}, {0: 3, 1: 6}, 12))
        with self.assertRaisesRegex(ValueError, "workers must be positive"):
            train_rank_step(model, [], workers=0)

    def test_extreme_scores_and_positive_only_group(self):
        rows = [candidate("a", "g", 1, -1e100), candidate("b", "g", 0, 1e100),
                candidate("c", "g", 1, 1e100)]
        model = Model({0: 1e250, 1: 1e100})
        report = train_rank_step(model, rows, workers=6)
        self.assertAlmostEqual(report["loss"] / 1e200, 1.0)
        self.assertEqual(report["pair_accuracy"], 0.25)
        self.assertTrue(all(map(math.isfinite, model.weights.values())))
        self.assertTrue(all(map(math.isfinite, model.accumulation.values())))
        self.assertAlmostEqual(model.accumulation[1] / 1e200, 1.0)
        positive_only = train_rank_step(model, [replace(rows[0], feature=None)])
        self.assertEqual(positive_only["loss"], 0)
        self.assertIsNone(positive_only["pair_accuracy"])

    def test_seeded_tail_and_execution_order(self):
        rows = Replay(generate(8000, 16)).rows(8100)
        by_group = defaultdict(list)
        for row in rows:
            by_group[row.group].append(row)
        pending = {group for group, members in by_group.items()
                   if any(row.label is None for row in members)}
        self.assertTrue(pending)
        self.assertTrue(any(row.label == 1 and row.group in pending for row in rows))
        eligible = {group for group, members in by_group.items()
                    if group not in pending and any(row.label == 1 for row in members)}
        shuffled = list(rows)
        random.Random(16).shuffle(shuffled)
        single, sharded = Model(), Model()
        for _ in range(3):
            expected = train_rank_step(single, rows)
            self.assertEqual(set(expected["groups"]), eligible)
            self.assertEqual(expected["samples"], [row.sample for row in rows if row.group in eligible])
            self.assertEqual(train_rank_step(sharded, shuffled, workers=7), expected)
            self.assertEqual(single, sharded)

    def test_cli_replays_delayed_feedback(self):
        def run(cutoff, *options):
            command = [sys.executable, "-m", "feedback", "train-rank", "--cutoff", str(cutoff),
                       "--chunk", "1", "--steps", "2", *options]
            return json.loads(subprocess.run(command, input=encode(example()), capture_output=True,
                                             check=True).stdout)

        self.assertEqual(run(19)["weights"], {})
        result = run(20, "--workers", "4", "--parallel")
        self.assertEqual(result, run(20))
        self.assertEqual([entry["groups"] for entry in result["history"]], [["g0"], ["g0"]])
        self.assertEqual([entry["pair_accuracy"] for entry in result["history"]], [0.5, 1.0])
        self.assertEqual(run(35)["history"][0]["groups"], ["g0", "g1"])


if __name__ == "__main__":
    unittest.main()
