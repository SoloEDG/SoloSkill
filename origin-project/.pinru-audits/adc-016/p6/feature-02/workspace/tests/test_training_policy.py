from dataclasses import replace
import json
import math
import random
import subprocess
import sys
import unittest

from feedback.events import encode
from feedback.replay import Replay
from feedback.training import Model, logistic, predict, train_step, vector
from feedback.workload import example


def eager_step(model, rows, freezes, decay, rate=0.1):
    model.step += 1
    gradients = {}
    losses = []
    samples = []
    for row in rows:
        if row.label is None:
            continue
        samples.append(row.sample)
        features = vector(row)
        logit = math.fsum(model.weights.get(key, 0) * value for key, value in features.items())
        signed = logit if row.label == 0 else -logit
        losses.append(max(signed, 0) + math.log1p(math.exp(-abs(signed))))
        for key, value in features.items():
            gradients.setdefault(key, []).append((logistic(logit) - row.label) * value)

    for key in model.weights.keys() | gradients.keys():
        if any(start <= model.step < stop for start, stop in freezes.get(key, ())):
            continue
        weight = model.weights.get(key, 0) * (1 - decay)
        if key in gradients:
            gradient = math.fsum(gradients[key]) / len(samples)
            square = model.accumulation.get(key, 0) + gradient * gradient
            model.accumulation[key] = square
            weight -= rate * gradient / (math.sqrt(square) + 1e-8)
        model.weights[key] = weight
    return math.fsum(losses) / len(samples) if samples else None


class TrainingPolicyTests(unittest.TestCase):
    rows = Replay(example()).rows(20)

    def test_matches_eager_reference_across_freezes_and_long_absence(self):
        first, second, unlabelled = self.rows
        first_key, second_key = [max(vector(row)) for row in (first, second)]
        cold = max(vector(replace(first, entity="cold")))
        self.assertEqual(len({first_key, second_key, cold}), 3)
        freezes = {0: [(11, 14), (2, 7), (4, 9), (9, 11)],
                   1: [(5, 7), (17, 25)], first_key: [(1, 3), (7, 10)],
                   second_key: [(19, 26)], cold: [(20, 90), (85, 300), (450, 555)],
                   90000: [(2, 505)]}
        weights = {0: 0.25, first_key: 0.75, cold: 0.9, 90000: -1.5, 90001: 1.1}
        squares = {0: 0.3, first_key: 0.5}
        decay = 0.003
        expected = Model(weights.copy(), squares.copy())
        actual = Model(weights, squares, freeze_intervals=freezes, decay=decay)
        rng = random.Random(16)
        for step in range(1, 603):
            if step == 600:
                rows = [replace(first, entity="cold"), second]
            elif step <= 26:
                rows = rng.choices(self.rows, k=5)
            else:
                rows = [unlabelled] if step % 5 else []
            for row in rows:
                self.assertEqual(predict(actual, row), predict(expected, row))
            result = train_step(actual, iter(rows), workers=3, parallel=step in (2, 7, 600))
            loss = eager_step(expected, rows, freezes, decay)
            self.assertEqual(result["step"], step)
            self.assertEqual(result["samples"], [row.sample for row in rows if row.label is not None])
            if loss is None:
                self.assertIsNone(result["loss"])
            else:
                self.assertAlmostEqual(result["loss"], loss, places=14)
            self.assertEqual(actual.accumulation, expected.accumulation)
            self.assertEqual(actual.weights[first_key], expected.weights[first_key])
            if step in (2, 7, 600, 602):
                self.assertEqual(predict(actual, first), predict(expected, first))
        self.assertEqual(dict(actual.weights), expected.weights)
        self.assertEqual(actual.weights.copy(), expected.weights)

    def test_frozen_prediction_and_absent_state(self):
        row = self.rows[0]
        key = max(vector(row))
        model = Model({key: 2.0}, {key: 0.75},
                      freeze_intervals={coord: [(1, 3)] for coord in vector(row)}, decay=1)
        for step in (1, 2):
            stats = train_step(model, [row])
            self.assertEqual(stats["step"], step)
            self.assertEqual(stats["loss"], math.log1p(math.exp(-2)))
            self.assertEqual(predict(model, row), logistic(2))
            self.assertEqual(dict(model.weights), {key: 2.0})
            self.assertEqual(model.accumulation, {key: 0.75})
        stats = train_step(model, [row], rate=0)
        self.assertEqual(stats["loss"], math.log1p(math.exp(-2)))
        self.assertEqual(model.accumulation[key], 0.75 + (logistic(2) - 1) ** 2)
        self.assertEqual(dict(model.weights), {coord: 0.0 for coord in vector(row)})

    def test_nonzero_initial_step_and_public_writes(self):
        model = Model({9: 8, 10: 6}, step=100, freeze_intervals={9: [(99, 102)]}, decay=0.5)
        train_step(model, [])
        self.assertEqual(model.weights.get(9), 8)
        model.weights[10] = 4
        del model.weights[9]
        model.weights[9] = 10
        train_step(model, [])
        self.assertEqual(dict(model.weights.items()), {9: 5, 10: 2})
        self.assertEqual(train_step(Model(), [self.rows[-1]])["step"], 0)
        self.assertEqual(train_step(Model(freeze_intervals={2: [(1, 2)]}), [])["step"], 1)

    def test_rounding_of_each_missed_decay_is_preserved(self):
        weights = {9: math.ulp(0.0), 10: 1e300}
        freezes = {10: [(10, 20)]}
        decay = 0.8
        actual = Model(weights, freeze_intervals=freezes, decay=decay)
        expected = Model(weights.copy())
        for _ in range(500):
            train_step(actual, [])
            eager_step(expected, [], freezes, decay)
        self.assertEqual(dict(actual.weights), expected.weights)
        self.assertGreater(actual.weights[10], 0)

        tiny = Model({9: math.ulp(0.0)}, decay=0.1)
        for _ in range(500):
            train_step(tiny, [])
        self.assertEqual(tiny.weights[9], math.ulp(0.0))

    def test_invalid_policy(self):
        for decay in (-0.1, 1.1, math.inf, math.nan, "0.1", True):
            with self.subTest(decay=decay), self.assertRaisesRegex(ValueError, "decay"):
                Model(decay=decay)
        for freezes in ([], {-1: [(1, 2)]}, {True: [(1, 2)]}, {2: None},
                        {2: [(0, 1)]}, {2: [(2, 2)]}, {2: [(4, 2)]},
                        {2: [(1, 2.5)]}, {2: [(1, 2, 3)]}):
            with self.subTest(freezes=freezes), self.assertRaisesRegex(ValueError, "freeze"):
                Model(freeze_intervals=freezes)

    def test_cli_reports_visible_weights_and_accepts_multiple_intervals(self):
        key = max(vector(self.rows[0]))
        args = [sys.executable, "-m", "feedback", "train", "--cutoff", "20", "--steps", "4",
                "--workers", "2", "--parallel", "--decay", "0.2",
                "--freeze", str(key), "1", "2", "--freeze", str(key), "3", "5"]
        process = subprocess.run(args, input=encode(example()), capture_output=True, check=True)
        report = json.loads(process.stdout)
        expected = Model()
        for _ in range(4):
            eager_step(expected, self.rows, {key: [(1, 2), (3, 5)]}, 0.2)
        self.assertEqual(report["weights"], {str(key): value for key, value in expected.weights.items()})
        self.assertEqual(report["squares"], {str(key): value for key, value in expected.accumulation.items()})
