import json
import subprocess
import sys
import unittest

from feedback.events import encode
from feedback.metrics import evaluate, window_brier
from feedback.replay import Replay, Row, WindowObservation
from feedback.workload import example


def run_metrics(events, cutoff, horizon):
    return subprocess.run([sys.executable, "-m", "feedback", "metrics", "--chunk", "1",
                           "--cutoff", str(cutoff), "--horizon", str(horizon)],
                          input=encode(events), capture_output=True)


class WindowMetricsTests(unittest.TestCase):
    def test_complete_tracking_matches_ordinary_brier_including_endpoints(self):
        observations = [WindowObservation("a", 0.75, 0, True),
                        WindowObservation("a", 0.6, 5, True),
                        WindowObservation("a", 0.2, 6, True),
                        WindowObservation("b", 0.4, 5, False),
                        WindowObservation("b", 0.3, 9, False)]
        scores = [item.score for item in observations]
        rows = [Row(str(index), "demo", 0, "g0", item.cohort, item.score, None, label, None)
                for index, (item, label) in enumerate(zip(observations, [1, 1, 0, 0, 0]))]
        report = window_brier(observations, 5)
        self.assertAlmostEqual(report["brier"], evaluate(rows, scores)["brier"])
        self.assertEqual(report["brier_bounds"], [report["brier"]] * 2)
        self.assertEqual(report["cohorts"]["a"]["positive"], 2)
        self.assertEqual(report["cohorts"]["b"]["negative"], 2)

    def test_tied_events_precede_censors_and_cohorts_use_exposure_weights(self):
        observations = [WindowObservation("short", 0.25, 2, True),
                        WindowObservation("short", 0.75, 2, False),
                        WindowObservation("short", 0.5, 2, False),
                        WindowObservation("short", 0.75, 5, False),
                        WindowObservation("long", 0.75, 5, True),
                        WindowObservation("long", 0.25, 5, False)]
        report = window_brier(observations, 5)
        self.assertEqual(report, window_brier(reversed(observations), 5))
        short, long = (report["cohorts"][name] for name in ("short", "long"))
        self.assertAlmostEqual(short["censor_survival"], 1 / 3)
        self.assertAlmostEqual(short["brier"], (0.5625 + 3 * 0.5625) / 4)
        self.assertEqual(long["censor_survival"], 1)
        self.assertEqual(long["brier"], 0.0625)
        self.assertAlmostEqual(report["brier"], 19 / 48)

    def test_no_support_reports_boundary_and_bounds_without_dropping_a_cohort(self):
        observations = [WindowObservation("short", 0.2, 2, False),
                        WindowObservation("long", 0.8, 3, True),
                        WindowObservation("long", 0.4, 3, False)]
        self.assertIsNotNone(window_brier(observations, 2)["brier"])
        report = window_brier(observations, 3)
        self.assertEqual(report["exposures"], 3)
        self.assertIsNone(report["brier"])
        self.assertEqual(report["unsupported_cohorts"], ["short"])
        self.assertEqual(report["cohorts"]["short"]["unsupported_from"], 3)
        self.assertEqual(report["cohorts"]["short"]["censor_survival"], 0)
        self.assertAlmostEqual(report["cohorts"]["long"]["brier"], 0.1)
        self.assertAlmostEqual(report["brier_bounds"][0], 0.08)
        self.assertAlmostEqual(report["brier_bounds"][1], 0.28)

    def test_rare_long_followup_is_not_clipped_or_treated_as_unsupported(self):
        observations = [WindowObservation("rare", 0.1, 2, False)] * 2047
        observations.append(WindowObservation("rare", 0.8, 10, False))
        observations.append(WindowObservation("regular", 0.5, 10, False))
        report = window_brier(observations, 10)
        rare = report["cohorts"]["rare"]
        self.assertEqual(rare["censor_survival"], 1 / 2048)
        self.assertEqual(rare["censored"], 2047)
        self.assertEqual(report["unsupported_cohorts"], [])
        self.assertAlmostEqual(rare["brier"], 0.64)
        self.assertAlmostEqual(report["brier"], (2048 * 0.64 + 0.25) / 2049)

    def test_empty_zero_horizon_and_all_positives(self):
        empty = window_brier([], 0)
        self.assertIsNone(empty["brier"])
        self.assertIsNone(empty["brier_bounds"])
        observations = [WindowObservation("a", 1.0, 0, True)]
        self.assertEqual(window_brier(observations, 100)["brier"], 0)
        observations.append(WindowObservation("b", 0.0, -1, False))
        report = window_brier(observations, 0)
        self.assertIsNone(report["brier"])
        self.assertEqual(report["cohorts"]["b"]["unsupported_from"], 0)
        for invalid in (-1, 0.5, True):
            with self.assertRaisesRegex(ValueError, "horizon"):
                window_brier([], invalid)


class WindowReplayTests(unittest.TestCase):
    def test_cli_visibility_and_explicit_followup_states(self):
        events = example(followup=True)
        at_20 = run_metrics(events, 20, 6)
        at_40 = run_metrics(events, 40, 6)
        self.assertEqual(at_20.returncode, 0, at_20.stderr)
        self.assertEqual(at_40.returncode, 0, at_40.stderr)
        early, late = json.loads(at_20.stdout), json.loads(at_40.stdout)
        self.assertEqual(early["exposures"], late["exposures"])
        self.assertEqual(early["cohorts"]["east"]["censored"], 1)
        self.assertEqual(late["cohorts"]["east"]["positive"], 2)
        self.assertEqual(early["cohorts"]["west"]["negative"], 1)
        self.assertAlmostEqual(late["brier"], 0.045)
        no_evidence = window_brier(Replay(example()).window_observations(40), 6)
        self.assertEqual(no_evidence["unsupported_cohorts"], ["east", "west"])

    def test_same_age_tracking_end_and_positive_and_visible_confirmations(self):
        events = example(followup=True)
        stopped = {"type": "followup", "id": "stop-a", "sample": "a", "status": "censored",
                   "time": 14, "seen": 14}
        checkpoint = dict(stopped, id="checkpoint-a", status="complete", time=13, seen=13)
        replay = Replay([stopped, *reversed(events), checkpoint, stopped])
        self.assertFalse(next(replay.window_observations(14)).positive)
        self.assertTrue(next(replay.window_observations(15)).positive)
        result = window_brier(replay.window_observations(20), 7)
        self.assertIn("west", result["unsupported_cohorts"])
        self.assertEqual(result["cohorts"]["west"]["unsupported_from"], 7)

    def test_reject_malformed_and_inconsistent_followup(self):
        events = example(followup=True)
        event = dict(events[-3], id="extra")
        for fields, message in [({"status": "unknown"}, b"invalid followup status"),
                                ({"time": 9}, b"predates impression"),
                                ({"time": 13}, b"conflicting first positives"),
                                ({"status": "complete"}, b"inconsistent followup"),
                                ({"status": "censored", "time": 13}, b"inconsistent followup")]:
            with self.subTest(fields=fields):
                result = run_metrics(events + [dict(event, **fields)], 20, 6)
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)
