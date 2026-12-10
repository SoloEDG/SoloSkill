"""Complete-label and fixed-window probability evaluation."""
from collections import defaultdict
from itertools import groupby
import math
from operator import itemgetter


def evaluate(rows, scores):
    rows, scores = list(rows), list(scores)
    if len(rows) != len(scores):
        raise ValueError("prediction count mismatch")
    losses = []
    squared = []
    for row, score in zip(rows, scores):
        if not 0 <= score <= 1:
            raise ValueError("score must be a probability")
        if row.label is None:
            continue
        probability = score if row.label == 1 else 1 - score
        losses.append(-math.log(max(probability, 1e-15)))
        squared.append((score - row.label) ** 2)
    size = len(losses)
    return {"labelled":size, "unlabelled":len(rows)-size,
            "brier":math.fsum(squared)/size if size else None,
            "log_loss":math.fsum(losses)/size if size else None}


def _window_stratum(samples, horizon):
    """Sweep one reverse KM risk set, processing positives before censoring at ties."""
    risk = size = len(samples)
    survival = 1.0
    unsupported_from = None
    positive = negative = censored = 0
    weighted, known, lower, upper = [], [], [], []
    samples.sort(key=itemgetter(0))
    for elapsed, batch in groupby(samples, key=itemgetter(0)):
        events = stops = 0
        for _, is_positive, score in batch:
            if is_positive:
                events += 1
                positive += 1
                loss = (1 - score) ** 2
            elif elapsed == horizon:
                negative += 1
                loss = score ** 2
            else:
                stops += 1
                censored += 1
                losses = (score ** 2, (1 - score) ** 2)
                lower.append(min(losses))
                upper.append(max(losses))
                continue
            known.append(loss)
            weighted.append(loss / survival)
        risk -= events
        if stops:
            if stops == risk:
                unsupported_from = elapsed + 1
            survival *= (risk - stops) / risk
            risk -= stops
    known_loss = math.fsum(known)
    return {"exposures": size, "positive": positive, "negative": negative, "censored": censored,
            "censor_survival": survival, "unsupported_from": unsupported_from,
            "brier": math.fsum(weighted) / size if unsupported_from is None else None,
            "brier_bounds": [(known_loss + math.fsum(lower)) / size,
                             (known_loss + math.fsum(upper)) / size]}


def window_brier(observations, horizon):
    """Estimate Brier loss for a first positive at elapsed time <= horizon."""
    if type(horizon) is not int or horizon < 0:
        raise ValueError("horizon must be a nonnegative integer")
    strata = defaultdict(list)
    for item in observations:
        if not 0 <= item.score <= 1:
            raise ValueError("score must be a probability")
        elapsed = item.elapsed
        if type(elapsed) is not int or elapsed < -1 or (elapsed < 0 and item.positive):
            raise ValueError("invalid followup elapsed time")
        strata[item.cohort].append((min(elapsed, horizon), item.positive and elapsed <= horizon,
                                   item.score))
    cohorts = {name: _window_stratum(samples, horizon) for name, samples in sorted(strata.items())}
    total = sum(report["exposures"] for report in cohorts.values())
    unsupported = [name for name, report in cohorts.items() if report["unsupported_from"] is not None]
    return {"horizon": horizon, "exposures": total,
            "brier": (math.fsum(report["brier"] * report["exposures"] for report in cohorts.values())
                      / total if total and not unsupported else None),
            "brier_bounds": [math.fsum(report["brier_bounds"][index] * report["exposures"]
                                       for report in cohorts.values()) / total
                             for index in (0, 1)] if total else None,
            "unsupported_cohorts": unsupported, "cohorts": cohorts}
