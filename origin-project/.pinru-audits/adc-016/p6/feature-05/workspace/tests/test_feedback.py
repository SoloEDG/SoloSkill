import json
import os
import math
import random
import subprocess
import unittest

from feedback.events import EventReader, encode
from feedback.replay import Replay
from feedback.training import Model, train_step
from feedback.metrics import evaluate
from feedback.workload import example


class ReaderTests(unittest.TestCase):
    def parse(self, chunks, limit=4096):
        reader = EventReader(limit)
        result = [item for chunk in chunks for item in reader.feed(chunk)]
        reader.finish()
        return result

    def test_every_cut(self):
        expected = example()
        data = encode(expected)
        for split in range(len(data) + 1):
            self.assertEqual(self.parse([data[:split], b"", data[split:]]), expected)
        self.assertEqual(self.parse(bytes([b]) for b in data), expected)
        randomizer = random.Random(16)
        for _ in range(40):
            cuts = sorted([0, len(data)] + randomizer.choices(range(len(data)), k=21))
            self.assertEqual(self.parse(data[a:b] for a,b in zip(cuts,cuts[1:])), expected)

    def test_reject_tail_and_invalid_encoding(self):
        data = encode(example()[:1])
        with self.assertRaisesRegex(ValueError, "truncated.*byte 0"):
            self.parse([data[:-1]])
        with self.assertRaisesRegex(ValueError, "invalid.*byte 0"):
            self.parse([b"\xff\n"])
        with self.assertRaisesRegex(ValueError, "record too long"):
            self.parse([data], limit=8)
        with self.assertRaisesRegex(ValueError, "invalid"):
            self.parse([bytes([11, 10])])
        with self.assertRaisesRegex(ValueError, "invalid"):
            event = dict(example()[0], entity=chr(0xd800))
            self.parse([json.dumps(event).encode() + b"\n"])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.parse([b'{"type":1,"type":2}\n'])


class PipelineTests(unittest.TestCase):
    def test_report_excludes_unseen_label_and_future_feature_time(self):
        replay = Replay(example())
        rows = replay.rows(20)
        self.assertEqual([row.sample for row in rows], ["a", "b", "c"])
        self.assertEqual([row.label for row in rows], [1, 0, None])
        self.assertEqual([row.feature.value for row in rows], [3.0, 4.0, 3.0])
        self.assertEqual(evaluate(rows, [0.75,0.25,0.0]),
                         {"labelled":2, "unlabelled":1, "brier":0.0625, "log_loss":-math.log(0.75)})
        self.assertEqual(replay.rows(40)[2].label, 1)

    def test_retries_and_conflicts(self):
        events = example()
        self.assertEqual(Replay(events + [events[0]]).rows(20), Replay(events).rows(20))
        with self.assertRaisesRegex(ValueError, "conflicting"):
            Replay(events + [{**events[0], "value":0.0}])

    def test_extra_field_values_keep_json_type(self):
        events = example()
        with self.assertRaisesRegex(ValueError, "conflicting"):
            Replay([{**events[0], "trace": True}, {**events[0], "trace": 1}])

    def test_training_retains_small_term_across_shards(self):
        events = []
        for i,value in enumerate((1e100,1,-1e100)):
            f = dict(example()[0], id=f"f{i}", entity=str(i), value=value)
            impression = dict(example()[3], id=f"s{i}", entity=str(i))
            label = dict(example()[7], id=f"l{i}", sample=f"s{i}")
            events.extend((f,impression,label))
        rows = Replay(events).rows(20)
        for workers in (1,2,3):
            model = Model()
            train_step(model, rows, workers)
            self.assertAlmostEqual(model.accumulation[1], (1/6)**2)

    def test_training_with_shared_sparse_coordinate(self):
        rows = Replay(example()).rows(20)
        model = Model()
        # Both labels contribute to shared coordinate 0 and cancel there.
        stats = train_step(model, rows, workers=3)
        self.assertEqual(stats["samples"], ["a","b"])
        self.assertAlmostEqual(stats["loss"], math.log(2))
        self.assertEqual(model.weights[0], 0)
        self.assertAlmostEqual(model.accumulation[1], 0.25 ** 2)
        self.assertAlmostEqual(model.weights[1], -0.1 * 0.25 / (0.25 + 1e-8))

    def test_training_distribution_agrees_to_roundoff(self):
        rows = Replay(example()).rows(40)
        first, second = Model(), Model()
        for _ in range(8):
            train_step(first, rows, workers=1)
            train_step(second, rows, workers=4, parallel=True)
        for key,val in first.weights.items():
            self.assertAlmostEqual(second.weights[key], val, places=14)


class NativeTests(unittest.TestCase):
    def command(self, command, data):
        return subprocess.run([os.getenv("FEEDBACK_NATIVE", "build/feedback-native"), command], input=data,
                              text=True, capture_output=True, check=True).stdout.splitlines()

    def test_lookup_tie_and_missing(self):
        data = "3 4\n2 5 7 101\n2 5 9 102\n2 10 11 103\n2 5\n9 20\n2 4\n2 10\n"
        self.assertEqual(self.command("lookup", data), ["102","-","-","103"])

    def test_rank_preserves_input_order_for_score_ties(self):
        self.assertEqual(self.command("rank","4 4\n7 2\n2 3\n8 2\n1 -3\n"),
                         ["2","7","8","1"])

    def test_window_median_snapshot_and_out_of_order_queries(self):
        revisions = """1 2 12 22 2 -
1 3 12 12 8 8
1 1 12 12 1 -100
1 2 20 20 25 11
1 4 14 19 7 -
1 2 12 15 10 8
1 5 18 18 27 25
1 2 10 10 2 -90
1 2 12 15 9 80
1 4 14 23 14 -3.5
1 2 12 12 30 70
1 4 14 14 6 17
1 3 12 12 8 8
4 2 16 17 16 -
4 2 16 16 15 2.5
"""
        queries = """1 1 10 20
1 1 12 17
1 1 12 20
1 2 10 20
9 1 0 20
1 1 12 12
1 1 20 10
1 1 9 10
1 1 17 18
4 1 0 20
1 1 10 20
"""
        for cutoff, expected in (
            (20, ["8", "-", "11", "8", "-", "-", "-", "-90", "25", "-", "8"]),
            (22, ["11", "-", "11", "8", "-", "-", "-", "-90", "25", "-", "11"]),
            (23, ["8", "-3.5", "11", "-3.5", "-", "-", "-", "-90", "25", "-", "8"]),
        ):
            with self.subTest(cutoff=cutoff):
                self.assertEqual(self.command("window-median", f"15 11 {cutoff}\n{revisions}{queries}"),
                                 expected)
        self.assertEqual(self.command("window-median", f"15 1 16\n{revisions}4 1 0 20\n"), ["2.5"])

    def test_window_median_empty_and_extreme_endpoints(self):
        self.assertEqual(self.command("window-median", "0 1 0\n1 1 0 10\n"), ["-"])
        self.assertEqual(self.command("window-median", "1 1 5\n1 2 3 5 1 -\n1 1 0 10\n"), ["-"])
        self.assertEqual(self.command("window-median", "0 0 0\n"), [])
        limit = 2**64 - 1
        data = (f"3 4 {limit}\n1 1 {limit} {limit} 1 -12\n"
                f"1 2 {limit} {limit} 2 0\n1 2 {limit-1} {limit} 3 120\n"
                f"1 1 {limit-1} {limit}\n1 2 {limit-1} {limit}\n"
                f"1 1 {limit} {limit}\n1 2 5 {limit-1}\n")
        self.assertEqual(self.command("window-median", data), ["0", "-12", "-", "-"])

    def test_window_median_rejects_invalid_value_and_conflicting_revision(self):
        for value in ("nan", "inf", "1junk", "1e999", ""):
            with self.subTest(value=value), self.assertRaises(subprocess.CalledProcessError):
                self.command("window-median", f"1 0 20\n1 2 5 7 1 {value}\n")
        with self.assertRaises(subprocess.CalledProcessError):
            self.command("window-median", "2 0 20\n1 2 5 7 1 4\n1 2 5 7 1 -\n")
