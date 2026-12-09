import math
import unittest
import numpy as np
from engine import execute, make_fixture, route


class NumericRoutingTests(unittest.TestCase):
    def test_unsorted_scores_and_ties(self):
        scores = np.array([[0.1, 0.9], [0.5, 0.5]])
        np.testing.assert_array_equal(route(scores, 2), [1, 0])

    def test_reference_and_grouped_outputs_preserve_input_rows(self):
        f = make_fixture(37, 7, 4, 123, 'balanced')
        reference = execute(f, 100, 'serial')
        grouped = execute(f, 100, 'grouped')
        np.testing.assert_array_equal(reference['assignments'], grouped['assignments'])
        np.testing.assert_allclose(reference['output'], grouped['output'], rtol=2e-13, atol=2e-13)
        # Independent scalar oracle for one row; not a call to the tested vector path.
        i = 11
        e = int(reference['assignments'][i])
        x, w, b = f['x'][i], f['weights'][e], f['bias'][e]
        expected = [math.tanh(math.fsum(float(x[k]) * float(w[k, j]) for k in range(7)) + float(b[j])) for j in range(7)]
        np.testing.assert_allclose(reference['output'][i], expected, rtol=2e-13, atol=2e-13)

    def test_overflow_has_no_computation_or_transfer_and_is_explicit(self):
        f = make_fixture(10, 3, 2, 42, 'hot')
        r = execute(f, 1, 'serial')
        self.assertEqual(int(np.sum(r['assignments'] >= 0)), 1)
        self.assertEqual(r['statuses'].count('overflow'), 9)
        self.assertTrue(np.all(r['output'][r['assignments'] < 0] == 0))
        self.assertEqual(sum(r['dispatch_bytes']), 0)  # hot expert0, all sources0

    def test_remote_payload_excludes_local_tokens(self):
        f = make_fixture(8, 5, 2, 1, 'balanced')
        f['source_devices'][:] = 0
        f['device_map'] = np.array([0, 1])
        r = execute(f, 99, 'grouped')
        remote = int(np.sum(r['assignments'] == 1))
        self.assertEqual(sum(r['dispatch_bytes']), remote * 5 * 8)

    def test_empty_input_and_zero_capacity(self):
        f = make_fixture(0, 3, 2, 2, 'balanced')
        self.assertEqual(execute(f, 0, 'serial')['output'].shape, (0, 3))
        f = make_fixture(5, 3, 2, 2, 'balanced')
        self.assertTrue(np.all(execute(f, 0, 'grouped')['assignments'] == -1))

    def test_rejects_non_float64_arithmetic_before_integer_overflow(self):
        for dtype in (np.int64, np.float32, np.complex128):
            f = make_fixture(1, 2, 1)
            f['x'] = np.full((1, 2), 2**40, dtype=dtype)
            f['weights'] = np.full((1, 2, 2), 2**40, dtype=dtype)
            for mode in ('serial', 'grouped'):
                with self.assertRaises(ValueError): execute(f, 1, mode)

    def test_nonfinite_intermediate_must_not_be_hidden_by_tanh(self):
        f = make_fixture(1, 2, 1)
        f['x'][:] = 1e308
        f['weights'][0] = [[1e308, 1e308], [-1e308, -1e308]]
        for mode in ('serial', 'grouped'):
            with self.assertRaises(FloatingPointError): execute(f, 1, mode)

    def test_dispatch_uses_actual_source_and_ignores_overflow(self):
        f = make_fixture(3, 2, 2)
        f['scores'] = np.array([[0., 1.], [1., 0.], [0., 1.]])
        f['source_devices'] = np.array([1, 1, 0])
        f['device_map'] = np.array([0, 1])
        for mode in ('serial', 'grouped'):
            result = execute(f, 1, mode)
            self.assertEqual(result['dispatch_bytes'], [16, 0])
            self.assertEqual(result['statuses'], ['processed', 'processed', 'overflow'])

    def test_rejects_nonfinite_duplicate_identity_and_invalid_shapes(self):
        f = make_fixture(3, 2, 2, 1, 'balanced')
        f['ids'][1] = f['ids'][0]
        with self.assertRaises(ValueError): execute(f, 2, 'serial')
        f = make_fixture(3, 2, 2, 1, 'balanced')
        f['scores'][0, 0] = np.nan
        with self.assertRaises(ValueError): execute(f, 2, 'serial')
        with self.assertRaises(ValueError): route(np.ones((2, 2)), -1)


if __name__ == '__main__':
    unittest.main()
