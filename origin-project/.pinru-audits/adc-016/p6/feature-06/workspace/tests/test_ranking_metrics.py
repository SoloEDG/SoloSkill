from fractions import Fraction
import json
import subprocess
import sys
import unittest

from feedback.events import encode
from feedback.metrics import evaluate
from feedback.replay import Replay


def exposure(sample, score, weight=1, seen=1):
    return {"type": "impression", "id": sample, "entity": "e", "time": 1,
            "seen": seen, "cohort": "c", "group": "g", "score": score, "weight": weight}


def revision(event_id, sample, label, seen=2, **fields):
    return {"type": "label", "id": event_id, "sample": sample, "time": 2,
            "seen": seen, "label": label, **fields}


class RankingMetricsTests(unittest.TestCase):
    def test_near_equal_brier_separates_ties_from_correct_and_inverted_order(self):
        rows = Replay([exposure("p", 0.5), exposure("n", 0.5),
                       revision("lp", "p", 1), revision("ln", "n", 0)]).rows(2)
        tied = evaluate(rows, [0.5, 0.5])
        ranked = evaluate(rows, [0.5001 if row.label else 0.4999 for row in rows])
        inverted = evaluate(rows, [0.4999 if row.label else 0.5001 for row in rows])
        for report in (tied, ranked, inverted):
            self.assertLess(abs(report["brier"] - 0.25), 0.001)
        self.assertEqual([tied["auc"], ranked["auc"], inverted["auc"]], [0.5, 1, 0])

    def test_atomic_revision_and_recovery_through_cli(self):
        initial = [exposure("p", 0.5, 2), exposure("n", 0.5, 3), exposure("q", 0.75, 1),
                   revision("lp", "p", 1), revision("ln", "n", 0), revision("lq", "q", 1)]
        flip = revision("p-flip", "p", 0, seen=4, score=0.875, weight=9)
        retract = revision("q-retract", "q", None, seen=5)
        resume = revision("q-resume", "q", 1, seen=6)
        events = initial + [resume, flip, retract, flip, retract, resume]
        cutoffs = [6, 3, 4, 5, 4, 0]
        args = [arg for cutoff in cutoffs for arg in ("--cutoff", str(cutoff))]
        result = subprocess.run([sys.executable, "-m", "feedback", "metrics", "--chunk", "1", *args],
                                input=encode(events), capture_output=True, check=True)
        reports = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual([report.pop("cutoff") for report in reports], cutoffs)
        self.assertEqual([report["auc"] for report in reports], [0.25, 2 / 3, 0.25, None, 0.25, None])
        self.assertEqual([report["labelled"] for report in reports], [3, 3, 3, 2, 3, 0])
        replay = Replay(events)
        for cutoff, report in zip(cutoffs, reports):
            rows = replay.rows(cutoff)
            self.assertEqual(report, evaluate(rows, [row.score for row in rows]))
        self.assertEqual(replay.metric_reports([]), [])
        self.assertEqual(reports[3]["unlabelled"], 1)
        self.assertEqual(reports[-1], {"labelled": 0, "unlabelled": 0, "brier": None,
                                       "log_loss": None, "auc": None})

    def test_exact_mass_survives_extreme_ties_and_class_removal(self):
        huge = 1e308
        tiny = 5e-324
        events = [exposure("heavy", 0.5, huge), exposure("small", 0.5, tiny),
                  exposure("win", 0.75, tiny), exposure("neg", 0.5, huge),
                  revision("lh", "heavy", 1), revision("ls", "small", 1),
                  revision("lw", "win", 1), revision("ln", "neg", 0),
                  revision("switch", "heavy", 0, seen=3),
                  revision("remove", "heavy", None, seen=4),
                  revision("zero", "neg", 0, seen=5, weight=0),
                  revision("return", "neg", 0, seen=6, weight=tiny)]
        reports = Replay(events).metric_reports(range(2, 7))
        exact_huge = Fraction(huge)
        exact_tiny = Fraction(tiny)
        initial = float((exact_huge / 2 + exact_tiny * Fraction(3, 2)) /
                        (exact_huge + 2 * exact_tiny))
        self.assertEqual([report["auc"] for report in reports], [initial, 0.75, 0.75, None, 0.75])
        self.assertEqual(reports[3]["labelled"], 3)

    def test_visibility_inheritance_and_same_seen_order(self):
        first = revision("a", "late", 0, seen=5, score=0.75, weight=3)
        last = revision("z", "late", 1, seen=5)
        too_early = revision("prior", "late", 0, seen=9, time=0, score=0, weight=9)
        retract = revision("retract", "late", None, seen=10, weight=4)
        replay = Replay([exposure("late", 0.25, seen=7), last, too_early, first, retract,
                         revision("restore", "late", 1, seen=11)])
        self.assertEqual(replay.rows(6), [])
        for cutoff, expected in [(7, (0.75, 1, 3, 2)), (9, (0.75, 1, 3, 2)),
                                 (10, (0.75, None, 4, None)), (11, (0.75, 1, 4, 2))]:
            row, = replay.rows(cutoff)
            self.assertEqual((row.score, row.label, row.weight, row.label_time), expected)
        self.assertEqual([report["labelled"] for report in replay.metric_reports([6, 7, 9, 10, 11])],
                         [0, 1, 1, 0, 1])
        with self.assertRaisesRegex(ValueError, "conflicting"):
            Replay([first, dict(first, weight=4)])

    def test_invalid_version_fields(self):
        for weight in (-1, True, "2", None, float("inf"), float("nan")):
            for event in (exposure("sample", 0.5, weight), revision("label", "sample", 1, weight=weight)):
                with self.subTest(event=event), self.assertRaisesRegex(ValueError, "weight"):
                    Replay([event])
        for score in (-0.01, 1.01, False, None, float("nan")):
            with self.subTest(score=score), self.assertRaisesRegex(ValueError, "score"):
                Replay([revision("label", "sample", 1, score=score)])
        for event in ({"type": "label", "id": "missing", "sample": "sample", "time": 2, "seen": 2},
                      revision("boolean", "sample", True), revision("nonbinary", "sample", 2)):
            with self.subTest(event=event), self.assertRaisesRegex(ValueError, "label"):
                Replay([event])
