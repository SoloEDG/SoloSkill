"""A bounded, single-worker request service around the real expert kernel."""
from concurrent.futures import Future
from dataclasses import dataclass
from queue import Full, Queue
from threading import Lock, Thread, current_thread
from time import perf_counter_ns
from typing import Optional

import numpy as np

from engine import execute


def _owned(array):
    value = np.array(array, copy=True)
    value.flags.writeable = False
    return value


@dataclass(frozen=True)
class ExpertModel:
    weights: np.ndarray
    bias: np.ndarray
    device_map: np.ndarray

    def __post_init__(self):
        for name in ('weights', 'bias', 'device_map'):
            object.__setattr__(self, name, _owned(getattr(self, name)))

    @classmethod
    def from_fixture(cls, fixture):
        return cls(fixture['weights'], fixture['bias'], fixture['device_map'])


@dataclass(frozen=True)
class Request:
    request_id: str
    ids: tuple
    samples: tuple
    x: np.ndarray
    scores: np.ndarray
    source_devices: np.ndarray
    capacity: int

    def __post_init__(self):
        object.__setattr__(self, 'ids', tuple(self.ids))
        object.__setattr__(self, 'samples', tuple(self.samples))
        for name in ('x', 'scores', 'source_devices'):
            object.__setattr__(self, name, _owned(getattr(self, name)))

    @classmethod
    def from_fixture(cls, request_id, fixture, capacity):
        return cls(request_id, tuple(fixture['ids']), tuple(fixture['samples']),
                   fixture['x'], fixture['scores'], fixture['source_devices'], capacity)


@dataclass(frozen=True)
class Response:
    request_id: str
    result: dict
    submitted_ns: int
    started_ns: int
    completed_ns: int


class RejectedRequest(RuntimeError):
    pass


class InferenceService:
    """One worker owns the execution queue; requests get one complete response or exception."""

    def __init__(self, model: ExpertModel, max_pending: int = 64, mode: str = 'grouped'):
        if type(max_pending) is not int or max_pending < 1:
            raise ValueError('max_pending must be positive')
        if mode not in ('serial', 'grouped'):
            raise ValueError('unknown execution mode')
        self._model = ExpertModel(model.weights, model.bias, model.device_map)
        self.mode = mode
        self.queue: Queue = Queue(max_pending)
        self.lock = Lock()
        self.seen = set()
        self.closed = False
        self.worker = Thread(target=self._work, name='expert-service', daemon=False)
        self.worker.start()

    def submit(self, request: Request) -> Future:
        if not isinstance(request.request_id, str) or not request.request_id:
            raise ValueError('request_id must be a nonempty string')
        future: Future = Future()
        with self.lock:
            if self.closed:
                raise RejectedRequest('service is closed')
            if request.request_id in self.seen:
                raise RejectedRequest('duplicate request ID')
            submitted_ns = perf_counter_ns()
            private_request = Request(request.request_id, request.ids, request.samples,
                                      request.x, request.scores, request.source_devices,
                                      request.capacity)
            try:
                self.queue.put_nowait((private_request, future, submitted_ns))
            except Full as exc:
                raise RejectedRequest('request queue is full') from exc
            self.seen.add(request.request_id)
        return future

    def _work(self):
        while True:
            item: Optional[tuple] = self.queue.get()
            try:
                if item is None:
                    return
                request, future, submitted_ns = item
                if not future.set_running_or_notify_cancel():
                    continue
                started_ns = perf_counter_ns()
                fixture = {'ids': request.ids, 'samples': request.samples,
                           'x': request.x, 'scores': request.scores,
                           'source_devices': request.source_devices,
                           'weights': self._model.weights, 'bias': self._model.bias,
                           'device_map': self._model.device_map}
                try:
                    result = execute(fixture, request.capacity, self.mode)
                    future.set_result(Response(request.request_id, result, submitted_ns,
                                               started_ns, perf_counter_ns()))
                except Exception as exc:
                    future.set_exception(exc)
            finally:
                self.queue.task_done()

    def close(self):
        if current_thread() is self.worker:
            raise RuntimeError('worker cannot close its own service')
        with self.lock:
            first_close = not self.closed
            self.closed = True
        if first_close:
            self.queue.put(None)
        self.worker.join()

    def __enter__(self):
        return self

    def __exit__(self, _type, _value, _traceback):
        self.close()
