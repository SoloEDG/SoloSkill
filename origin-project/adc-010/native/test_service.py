import threading
import time
import unittest
from unittest.mock import patch

import numpy as np

import service
from engine import execute, make_fixture


class RequestServiceTests(unittest.TestCase):
    def setUp(self):
        self.fixture = make_fixture(17, 5, 3, 31, 'balanced')
        self.model = service.ExpertModel.from_fixture(self.fixture)

    def request(self, request_id, capacity=8):
        return service.Request.from_fixture(request_id, self.fixture, capacity)

    def test_two_requests_keep_identity_and_exact_reference(self):
        expected = execute(self.fixture, 8, 'grouped')
        with service.InferenceService(self.model, max_pending=2) as runner:
            futures = [runner.submit(self.request('r1')), runner.submit(self.request('r2'))]
            responses = [future.result(timeout=5) for future in futures]
        self.assertEqual([r.request_id for r in responses], ['r1', 'r2'])
        for response in responses:
            self.assertLessEqual(response.submitted_ns, response.started_ns)
            self.assertLessEqual(response.started_ns, response.completed_ns)
            np.testing.assert_array_equal(response.result['assignments'], expected['assignments'])
            np.testing.assert_allclose(response.result['output'], expected['output'], rtol=2e-13, atol=2e-13)

    def test_model_owns_parameters_and_bad_request_does_not_publish_output(self):
        self.fixture['weights'][:] = 0
        good = self.request('good')
        self.fixture['x'][:] = 0
        bad_fixture = make_fixture(4, 5, 3, 34)
        bad_fixture['scores'][0, 0] = np.nan
        bad = service.Request.from_fixture('bad', bad_fixture, 2)
        with service.InferenceService(self.model) as runner:
            with self.assertRaises(ValueError):
                runner.submit(bad).result(timeout=5)
            actual = runner.submit(good).result(timeout=5)
        expected_fixture = dict(self.fixture, x=good.x, weights=self.model.weights,
                                bias=self.model.bias, device_map=self.model.device_map)
        expected = execute(expected_fixture, 8, 'grouped')
        np.testing.assert_array_equal(actual.result['output'], expected['output'])

    def test_bounded_queue_duplicate_id_and_close(self):
        for invalid_limit in (0, True, 1.5):
            with self.assertRaises(ValueError):
                service.InferenceService(self.model, max_pending=invalid_limit)
        entered = threading.Event()
        release = threading.Event()
        original = service.execute

        def held(*args, **kwargs):
            entered.set()
            self.assertTrue(release.wait(5))
            return original(*args, **kwargs)

        with patch.object(service, 'execute', side_effect=held):
            with service.InferenceService(self.model, max_pending=1) as runner:
                with self.assertRaises(ValueError):
                    runner.submit(self.request(''))
                first = runner.submit(self.request('first'))
                self.assertTrue(entered.wait(5))
                second = runner.submit(self.request('second'))
                with self.assertRaises(service.RejectedRequest):
                    runner.submit(self.request('third'))
                with self.assertRaises(service.RejectedRequest):
                    runner.submit(self.request('second'))
                release.set()
                self.assertEqual(first.result(timeout=5).request_id, 'first')
                self.assertEqual(second.result(timeout=5).request_id, 'second')
            with self.assertRaises(service.RejectedRequest):
                runner.submit(self.request('after-close'))

    def test_submit_snapshots_queued_input_and_service_model(self):
        entered = threading.Event()
        release = threading.Event()
        original_execute = service.execute
        calls = [0]

        def held(*args, **kwargs):
            calls[0] += 1
            if calls[0] == 1:
                entered.set()
                self.assertTrue(release.wait(5))
            return original_execute(*args, **kwargs)

        expected = execute(self.fixture, 8, 'grouped')['output']
        first = self.request('first')
        second = self.request('second')
        with patch.object(service, 'execute', side_effect=held):
            with service.InferenceService(self.model, max_pending=2) as runner:
                a = runner.submit(first)
                self.assertTrue(entered.wait(5))
                b = runner.submit(second)
                second.x.flags.writeable = True
                second.x[:] = 0
                self.model.weights.flags.writeable = True
                self.model.weights[:] = 0
                release.set()
                a.result(timeout=5)
                actual = b.result(timeout=5)
        np.testing.assert_array_equal(actual.result['output'], expected)

    def test_every_concurrent_close_waits_for_worker(self):
        entered = threading.Event()
        release = threading.Event()
        original_execute = service.execute

        def held(*args, **kwargs):
            entered.set()
            self.assertTrue(release.wait(5))
            return original_execute(*args, **kwargs)

        with patch.object(service, 'execute', side_effect=held):
            runner = service.InferenceService(self.model, max_pending=1)
            first = runner.submit(self.request('first'))
            self.assertTrue(entered.wait(5))
            second = runner.submit(self.request('second'))
            closer_a = threading.Thread(target=runner.close)
            closer_b = threading.Thread(target=runner.close)
            try:
                closer_a.start()
                deadline = time.monotonic() + 2
                while not runner.closed and time.monotonic() < deadline:
                    time.sleep(.001)
                self.assertTrue(runner.closed)
                closer_b.start()
                closer_b.join(timeout=.05)
                self.assertTrue(closer_b.is_alive())
                self.assertFalse(second.done())
            finally:
                release.set()
                closer_a.join(timeout=5)
                if closer_b.ident is not None:
                    closer_b.join(timeout=5)
            self.assertFalse(closer_a.is_alive())
            self.assertFalse(closer_b.is_alive())
            self.assertTrue(first.done() and second.done())


if __name__ == '__main__':
    unittest.main()
