"""One synchronous sparse logistic step with mergeable worker contributions."""
from bisect import bisect_right
from collections import defaultdict
from collections.abc import Mapping, MutableMapping
from concurrent.futures import ProcessPoolExecutor
from dataclasses import InitVar, dataclass, field
from functools import partial
import hashlib
from itertools import chain
import math


class _FreezeSchedule:
    def __init__(self, intervals):
        merged = []
        try:
            pairs = []
            for start, stop in intervals:
                if type(start) is not int or type(stop) is not int or not 1 <= start < stop:
                    raise ValueError
                pairs.append((start, stop))
        except (TypeError, ValueError) as error:
            raise ValueError("freeze intervals must be positive integer pairs with start < stop") from error
        for start, stop in sorted(pairs):
            if merged and start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(stop, merged[-1][1]))
            else:
                merged.append((start, stop))
        self.starts = []
        self.stops = []
        self.prefix = [0]
        for start, stop in merged:
            self.starts.append(start)
            self.stops.append(stop)
            self.prefix.append(self.prefix[-1] + stop - start)

    def contains(self, step):
        index = bisect_right(self.starts, step) - 1
        return index >= 0 and step < self.stops[index]

    def through(self, step):
        """Count frozen steps up to and including the given step."""
        index = bisect_right(self.starts, step) - 1
        if index < 0:
            return 0
        return self.prefix[index] + min(step + 1, self.stops[index]) - self.starts[index]


class _DecayedWeights(MutableMapping):
    """Expose current weights without materializing untouched coordinates each step."""
    def __init__(self, weights, step, freezes, factor):
        self._values = dict(weights)
        self._initial_step = self.step = step
        self._freezes = freezes
        self._factor = factor
        self._checkpoint = {}

    def __getitem__(self, key):
        value = self._values[key]
        step = self.step
        previous = self._checkpoint.get(key, self._initial_step)
        if previous == step:
            return value
        count = step - previous
        schedule = self._freezes.get(key)
        if schedule is not None:
            count -= schedule.through(step) - schedule.through(previous)
        if not count:
            return value
        factor = self._factor
        for _ in range(count):
            decayed = value * factor
            if decayed == value:
                value = decayed
                break
            value = decayed
        self[key] = value
        return value

    def __setitem__(self, key, value):
        self._values[key] = value
        self._checkpoint[key] = self.step

    def __delitem__(self, key):
        del self._values[key]
        self._checkpoint.pop(key, None)

    def __iter__(self):
        return iter(self._values)

    def __len__(self):
        return len(self._values)

    def __contains__(self, key):
        return key in self._values

    def copy(self):
        return dict(self)


@dataclass
class Model:
    weights: MutableMapping = field(default_factory=dict)
    accumulation: dict = field(default_factory=dict)
    step: int = 0
    freeze_intervals: InitVar[Mapping] = None
    decay: InitVar[float] = 0.0

    def __post_init__(self, freeze_intervals, decay):
        if type(decay) not in (float, int) or not 0 <= decay <= 1:
            raise ValueError("decay must be a number in [0, 1]")
        if freeze_intervals is not None and not isinstance(freeze_intervals, Mapping):
            raise ValueError("freeze_intervals must map coordinates to intervals")
        self._freezes = {}
        if freeze_intervals is not None:
            for key, intervals in freeze_intervals.items():
                if type(key) is not int or key < 0:
                    raise ValueError("freeze coordinates must be nonnegative integers")
                schedule = _FreezeSchedule(intervals)
                if schedule.starts:
                    self._freezes[key] = schedule
        self._decay_factor = 1.0 - decay
        self._advance_empty = bool(self._freezes) or decay != 0
        if decay:
            self.weights = _DecayedWeights(self.weights, self.step, self._freezes, self._decay_factor)

    def _advance(self, step):
        self.step = step
        if isinstance(self.weights, _DecayedWeights):
            self.weights.step = step


def vector(row):
    value = row.feature.value if row.feature else 0
    entity = int.from_bytes(hashlib.blake2b(row.entity.encode(), digest_size=8).digest(), "big")
    return {0: 1, 1: value, 2 + entity % 65536: 1}


def logistic(logit):
    if logit < 0:
        tail = math.exp(logit)
        return tail / (1 + tail)
    return 1 / (1 + math.exp(-logit))


def predict(model, row):
    return logistic(math.fsum(model.weights.get(key,0)*v for key,v in vector(row).items()))


def contribution(rows, weights):
    return _contribution(((row.label, vector(row)) for row in rows), weights)


def _contribution(samples, weights):
    gradients = defaultdict(list)
    losses = []
    for label, features in samples:
        logit = math.fsum(weights.get(key,0)*v for key,v in features.items())
        signed = logit if label == 0 else -logit
        losses.append(max(signed,0) + math.log1p(math.exp(-abs(signed))))
        residual = logistic(logit) - label
        for key, value in features.items():
            gradients[key].append(residual * value)
    return gradients, math.fsum(losses)


def train_step(model, rows, workers=1, rate=0.1, parallel=False):
    if workers < 1:
        raise ValueError("workers must be positive")
    labelled = [row for row in rows if row.label is not None]
    if not labelled:
        if model._advance_empty:
            model._advance(model.step + 1)
        return {"step":model.step,"samples":[],"loss":None}
    use_processes = parallel and workers > 1
    if use_processes or isinstance(model.weights, _DecayedWeights):
        samples = [(row.label, vector(row)) for row in labelled]
        touched = {key for _, features in samples for key in features}
        weights = {key: model.weights.get(key, 0) for key in touched}
        shards = [samples[index::workers] for index in range(workers)]
        run = partial(_contribution, weights=weights)
    else:
        weights = model.weights
        shards = [labelled[index::workers] for index in range(workers)]
        run = partial(contribution, weights=weights)
    if use_processes:
        with ProcessPoolExecutor(max_workers=workers) as executor:
            results = list(executor.map(run, shards))
    else:
        results = [run(shard) for shard in shards]
    step = model.step + 1
    keys = set().union(*(gradient for gradient, _ in results))
    updates = {}
    for key in sorted(keys):
        schedule = model._freezes.get(key)
        if schedule is not None and schedule.contains(step):
            continue
        gradient = math.fsum(chain.from_iterable(part.get(key, ()) for part, _ in results)) / len(labelled)
        square = model.accumulation.get(key,0) + gradient * gradient
        model.accumulation[key] = square
        updates[key] = weights.get(key, 0) * model._decay_factor - rate * gradient / (math.sqrt(square) + 1e-8)
    model._advance(step)
    model.weights.update(updates)
    return {"step":model.step, "samples":[row.sample for row in labelled],
            "loss":math.fsum(loss for _, loss in results) / len(labelled)}
