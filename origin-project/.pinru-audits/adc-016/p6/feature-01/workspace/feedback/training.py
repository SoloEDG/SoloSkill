"""One synchronous sparse logistic step with mergeable worker contributions."""
from collections import defaultdict
from collections.abc import Mapping
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from functools import partial
import hashlib
from itertools import chain
import math


@dataclass
class Model:
    weights: dict = field(default_factory=dict)
    accumulation: dict = field(default_factory=dict)
    step: int = 0
    accumulation_mode: str = "batch"

    def __post_init__(self):
        if self.accumulation_mode not in ("batch", "exposure"):
            raise ValueError("accumulation_mode must be 'batch' or 'exposure'")

    def __setattr__(self, name, value):
        if name == "accumulation_mode" and name in self.__dict__:
            raise AttributeError("a model's accumulation_mode cannot be changed")
        super().__setattr__(name, value)

    def __delattr__(self, name):
        if name == "accumulation_mode":
            raise AttributeError("a model's accumulation_mode cannot be deleted")
        super().__delattr__(name)


def vector(row):
    value = row.feature.value if row.feature else 0
    entity = int.from_bytes(hashlib.blake2b(row.entity.encode(), digest_size=8).digest(), "big")
    return {0: 1, 1: value, 2 + entity % 65536: 1}


def _coordinates(features):
    if isinstance(features, Mapping):
        return features
    values = defaultdict(list)
    for key, value in features:
        values[key].append(value)
    return {key: math.fsum(terms) for key, terms in values.items()}


def logistic(logit):
    if logit < 0:
        tail = math.exp(logit)
        return tail / (1 + tail)
    return 1 / (1 + math.exp(-logit))


def predict(model, row, *, vectorizer=None):
    vectorize = vector if vectorizer is None else vectorizer
    features = _coordinates(vectorize(row))
    return logistic(math.fsum(model.weights.get(key,0)*value for key,value in features.items()))


def contribution(rows, weights, *, vectorizer=None):
    vectorize = vector if vectorizer is None else vectorizer
    gradients = defaultdict(list)
    losses = []
    for row in rows:
        features = _coordinates(vectorize(row))
        logit = math.fsum(weights.get(key,0)*value for key,value in features.items())
        signed = logit if row.label == 0 else -logit
        losses.append(max(signed,0) + math.log1p(math.exp(-abs(signed))))
        residual = logistic(logit) - row.label
        for key, value in features.items():
            gradients[key].append(residual * value)
    return gradients, math.fsum(losses)


def train_step(model, rows, workers=1, rate=0.1, parallel=False, *,
               accumulation_mode=None, vectorizer=None):
    if workers < 1:
        raise ValueError("workers must be positive")
    if accumulation_mode is not None and accumulation_mode != model.accumulation_mode:
        raise ValueError(f"accumulation_mode {accumulation_mode!r} does not match "
                         f"model state ({model.accumulation_mode!r})")
    labelled = [row for row in rows if row.label is not None]
    if not labelled:
        return {"step":model.step,"samples":[],"loss":None}
    shards = [labelled[index::workers] for index in range(workers)]
    run = partial(contribution, weights=model.weights, vectorizer=vectorizer)
    if parallel and workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as executor:
            results = list(executor.map(run, shards))
    else:
        results = [run(shard) for shard in shards]
    count = len(labelled)
    by_exposure = model.accumulation_mode == "exposure"
    keys = set().union(*(gradient for gradient, _ in results))
    for key in sorted(keys):
        parts = [part.get(key, ()) for part, _ in results]
        gradient = math.fsum(chain.from_iterable(parts)) / count
        energy = (math.fsum(term * term for term in chain.from_iterable(parts)) / count
                  if by_exposure else gradient * gradient)
        square = model.accumulation.get(key,0) + energy
        model.accumulation[key] = square
        model.weights[key] = model.weights.get(key,0) - rate * gradient / (math.sqrt(square) + 1e-8)
    model.step += 1
    return {"step":model.step, "samples":[row.sample for row in labelled],
            "loss":math.fsum(loss for _, loss in results) / count}
