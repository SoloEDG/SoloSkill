import os
import unittest
from unittest.mock import patch
import numpy as np
from contrastive import bounded
from contrastive.engine import Trainer, reference
from contrastive.objective import anchor_loss
from contrastive.pairs import synthetic
from contrastive.state import State
from contrastive.towers import encode, pullback


class Bounded(unittest.TestCase):
    def test_owned_objective_all_global_keys(self):
        rng = np.random.default_rng(122)
        a, b = rng.normal(size=(2, 37, 5))
        expected = anchor_loss(a, b, np.arange(37), .7)
        for rows in (1, 7, 16, 64):
            parts = [bounded.owned_objective(a, b, np.arange(lo, hi), .7, rows)
                     for lo, hi in ((0, 1), (1, 1), (1, 37))]
            for k in (0, 3):
                np.testing.assert_allclose(sum(p[k] for p in parts), expected[k], rtol=0, atol=1e-12)
            for k in (1, 2):
                np.testing.assert_allclose(np.concatenate([p[k] for p in parts]), expected[k], rtol=0, atol=1e-12)

    def test_zero_norm_derivative(self):
        state = State.fresh(3, 4, 5, 2)
        y, cache = encode(np.zeros((1, 3)), state.params, 'left')
        g = np.array([[.3, -.2]])
        result = pullback(g, cache, state.params, 'left')
        expected = (g @ state.params['left_w2'].T / 1e-6)[0]
        np.testing.assert_allclose(result['left_b1'], expected, rtol=1e-15)
        self.assertGreater(np.linalg.norm(result['left_b1']), 1)

    def test_local_work_and_late_failure(self):
        state = State.fresh(3, 4, 19, 5)
        data = synthetic(39, 3, 4, 122)
        expected, ref = reference(state, data)
        before = state.fingerprint()
        # Spawned workers import clean modules; any parent encoding fails here.
        with patch('contrastive.bounded.features', side_effect=AssertionError('parent encoded')):
            with Trainer(3, block_rows=7) as trainer:
                with self.assertRaises(RuntimeError):
                    trainer.step(state, data, [1, 0, 38], crash_rank=2, crash_phase='after_backward')
                self.assertEqual(state.fingerprint(), before)
                got, report = trainer.step(state, data, [1, 0, 38])
        self.assertEqual(len(set(report['worker_pids'])), 3)
        self.assertNotIn(os.getpid(), report['worker_pids'])
        for group in ('params', 'm', 'v'):
            for key, value in getattr(expected, group).items():
                np.testing.assert_allclose(getattr(got, group)[key], value, rtol=0, atol=1e-11)
        for key, value in ref['gradients'].items():
            np.testing.assert_allclose(report['gradients'][key], value, rtol=0, atol=1e-11)

    def test_invalid_tile(self):
        for rows in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):Trainer(block_rows=rows)
