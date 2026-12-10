"""Synchronous listwise training over complete, positive-bearing groups."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import chain, groupby
import math
from operator import itemgetter

from .training import apply_gradient, vector


def pair_accuracy(scores, positives):
    """Fraction of within-group positive/negative pairs ordered correctly, ties half."""
    negatives = len(scores) - positives
    if not negatives:
        return None
    negatives_below = twice_wins = 0
    for _, tied in groupby(sorted(scores), key=itemgetter(0)):
        tied_positives = tied_size = 0
        for _, label in tied:
            tied_size += 1
            tied_positives += label
        tied_negatives = tied_size - tied_positives
        twice_wins += tied_positives * (2 * negatives_below + tied_negatives)
        negatives_below += tied_negatives
    return twice_wins / (2 * positives * negatives)


def rank_contribution(groups, weights):
    """Return loss per group and unrounded sparse gradient terms for reduction."""
    gradients = defaultdict(list)
    losses, accuracies = [], []
    for rows, positives in groups:
        features = [vector(row) for row in rows]
        logits = [math.fsum(weights.get(key, 0) * value for key, value in sample.items() if key)
                  for sample in features]
        peak = max(logits)
        shifted = [logit - peak for logit in logits]
        masses = [math.exp(logit) for logit in shifted]
        total = math.fsum(masses)
        share = 1 / positives
        positive_mean = math.fsum(logit * share for row, logit in zip(rows, shifted) if row.label)
        losses.append(math.log(total) - positive_mean)
        if positives < len(rows):
            scores = [(logit, row.label) for row, logit in zip(rows, logits)]
            accuracies.append(pair_accuracy(scores, positives))
        for row, sample, mass in zip(rows, features, masses):
            residual = mass / total - row.label * share
            for key, value in sample.items():
                if key:
                    gradients[key].append(residual * value)
    return gradients, losses, accuracies


def train_rank_shards(model, shards, rate=0.1, parallel=False):
    """Train on disjoint row shards from one snapshot; group membership spans shards."""
    shards = list(shards)
    workers = len(shards)
    if not workers:
        raise ValueError("workers must be positive")
    groups = defaultdict(list)
    for row in chain.from_iterable(shards):
        groups[row.group].append(row)
    eligible = {}
    for group, rows in groups.items():
        positives = 0
        for row in rows:
            if row.label is None:
                break
            positives += row.label
        else:
            if positives:
                eligible[group] = (rows, positives)

    group_ids = sorted(eligible)
    count = len(group_ids)
    if not count:
        return {"step":model.step, "groups":[], "samples":[], "loss":None,
                "pair_accuracy":None, "comparable_groups":0}
    complete = [eligible[group] for group in group_ids]
    jobs = [complete[index::workers] for index in range(workers)]
    run = partial(rank_contribution, weights=model.weights)
    if parallel and workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as executor:
            results = list(executor.map(run, jobs))
    else:
        results = [run(job) for job in jobs]

    keys = set().union(*(gradient for gradient, _, _ in results))
    for key in sorted(keys):
        gradient = math.fsum(chain.from_iterable(part.get(key, ()) for part, _, _ in results))
        apply_gradient(model, key, gradient / count, rate)
    apply_gradient(model, 0, 0.0, rate)
    model.step += 1
    samples = sorted(chain.from_iterable(rows for rows, _ in complete),
                     key=lambda row: (row.time, row.sample))
    loss = math.fsum(chain.from_iterable(losses for _, losses, _ in results)) / count
    accuracies = list(chain.from_iterable(values for _, _, values in results))
    return {"step":model.step, "groups":group_ids, "samples":[row.sample for row in samples],
            "loss":loss, "pair_accuracy":math.fsum(accuracies)/len(accuracies) if accuracies else None,
            "comparable_groups":len(accuracies)}


def train_rank_step(model, rows, workers=1, rate=0.1, parallel=False):
    """Split by row before reuniting groups, just as for externally sharded input."""
    if workers < 1:
        raise ValueError("workers must be positive")
    rows = list(rows)
    return train_rank_shards(model, (rows[index::workers] for index in range(workers)),
                             rate=rate, parallel=parallel)
