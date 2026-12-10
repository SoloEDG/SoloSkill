from dataclasses import asdict, replace
import json
import math
import subprocess
import sys
import unittest

from feedback.events import encode
from feedback.replay import Replay
from feedback.training import Model, predict, train_step
from feedback.workload import example


def colliding_vector(row):
    return {
        "positive": [(0, 1), (4, 1), (4, 3), (9, 2), (9, -2),
                     (23, 1e100), (23, 1), (23, -1e100)],
        "negative": [(0, 1), (4, 4)],
        "other": [(7, 2)],
        "small-a": [(4, 0.125), (4, 0.125)],
        "small-b": [(4, 0.25)],
    }[row.sample]


def reference_step(weights, squares, rows):
    coordinates = {
        "positive": {0: 1, 4: 4, 9: 0, 23: 1},
        "negative": {0: 1, 4: 4},
        "other": {7: 2},
        "small-a": {4: 0.25},
        "small-b": {4: 0.25},
    }
    gradients = []
    losses = []
    for row in rows:
        if row.label is None:
            continue
        features = coordinates[row.sample]
        probability = 1 / (1 + math.exp(-sum(weights.get(key, 0) * value
                                             for key, value in features.items())))
        losses.append(-math.log(probability if row.label else 1 - probability))
        gradients.append({key: (probability - row.label) * value
                          for key, value in features.items()})
    for key in sorted({key for sample in gradients for key in sample}):
        terms = [sample.get(key, 0) for sample in gradients]
        average = math.fsum(terms) / len(terms)
        squares[key] = squares.get(key, 0) + math.fsum(term ** 2 for term in terms) / len(terms)
        weights[key] = weights.get(key, 0) - 0.1 * average / (math.sqrt(squares[key]) + 1e-8)
    return math.fsum(losses) / len(losses)


class ExposureTrainingTests(unittest.TestCase):
    def setUp(self):
        row = Replay(example()).rows(20)[0]
        self.pending = replace(row, sample="pending", label=None)
        self.cancel = [replace(row, sample="positive", label=0), self.pending,
                       replace(row, sample="negative", label=1),
                       replace(row, sample="other", label=1)]
        self.following = [replace(row, sample="small-a", label=0),
                          replace(row, sample="small-b", label=0)]

    def test_multistep_against_independent_single_batch_reference(self):
        single = Model(accumulation_mode="exposure")
        sharded = Model(accumulation_mode="exposure")
        processes = Model(accumulation_mode="exposure")
        weights, squares = {}, {}
        for step, rows in enumerate([self.cancel, self.following, self.cancel, self.following], 1):
            expected_loss = reference_step(weights, squares, rows)
            for model, workers, parallel in ((single, 1, False), (sharded, 7, False),
                                             (processes, 7, True)):
                report = train_step(model, rows, workers, parallel=parallel,
                                    vectorizer=colliding_vector)
                self.assertEqual(report["step"], step)
                self.assertEqual(report["samples"], [row.sample for row in rows if row.label is not None])
                self.assertAlmostEqual(report["loss"], expected_loss, places=14)
                self.assertEqual(model.weights.keys(), weights.keys())
                self.assertEqual(model.accumulation.keys(), squares.keys())
                for key in weights:
                    self.assertAlmostEqual(model.weights[key], weights[key], places=14)
                    self.assertAlmostEqual(model.accumulation[key], squares[key], places=14)

    def test_cancellation_retains_energy_and_dampens_later_update(self):
        batch, exposure = Model(), Model(accumulation_mode="exposure")
        for model in (batch, exposure):
            train_step(model, self.cancel, 7, vectorizer=colliding_vector)
            self.assertEqual(model.weights[4], 0)
        self.assertEqual(batch.accumulation[4], 0)
        self.assertEqual(exposure.accumulation[4], 8 / 3)
        self.assertEqual(exposure.accumulation[9], 0)
        self.assertEqual(exposure.accumulation[23], 0.25 / 3)
        for model in (batch, exposure):
            train_step(model, self.following, 7, vectorizer=colliding_vector)
        self.assertLess(abs(exposure.weights[4]), abs(batch.weights[4]))
        self.assertAlmostEqual(predict(exposure, self.following[0], vectorizer=colliding_vector),
                               1 / (1 + math.exp(-0.25 * exposure.weights[4])))

    def test_resume_requires_matching_mode_and_empty_batches_are_noops(self):
        for mode, wrong_mode in (("batch", "exposure"), ("exposure", "batch")):
            model = Model(accumulation_mode=mode)
            train_step(model, self.cancel, vectorizer=colliding_vector)
            state = asdict(model)
            if mode == "batch":
                state.pop("accumulation_mode")
            resumed = Model(**state)
            before = asdict(resumed)
            with self.assertRaises(AttributeError):
                resumed.accumulation_mode = wrong_mode
            with self.assertRaises(AttributeError):
                del resumed.accumulation_mode
            for rows in (self.following, [self.pending], []):
                with self.assertRaisesRegex(ValueError, "does not match model state"):
                    train_step(resumed, rows, 7, accumulation_mode=wrong_mode,
                               vectorizer=colliding_vector)
                self.assertEqual(asdict(resumed), before)
            for rows in ([self.pending], []):
                self.assertEqual(train_step(resumed, rows, 7, accumulation_mode=mode),
                                 {"step": 1, "samples": [], "loss": None})
                self.assertEqual(asdict(resumed), before)
            for candidate in (model, resumed):
                train_step(candidate, self.following, 7, accumulation_mode=mode,
                           vectorizer=colliding_vector)
            self.assertEqual(asdict(resumed), asdict(model))
        with self.assertRaisesRegex(ValueError, "accumulation_mode"):
            Model(accumulation_mode="invalid")

    def test_cli_selects_exposure_without_changing_default(self):
        command = [sys.executable, "-m", "feedback", "train", "--cutoff", "20", "--workers", "7"]
        for flags, mode, expected in (([], "batch", 0),
                                      (["--accumulation-mode", "exposure"], "exposure", 0.25)):
            result = subprocess.run(command + flags, input=encode(example()),
                                    capture_output=True, check=True)
            report = json.loads(result.stdout)
            self.assertEqual(report["accumulation_mode"], mode)
            self.assertEqual(report["weights"]["0"], 0)
            self.assertEqual(report["squares"]["0"], expected)
