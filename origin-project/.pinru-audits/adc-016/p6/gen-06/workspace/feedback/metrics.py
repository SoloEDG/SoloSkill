"""Complete-label evaluation at the selected observation cutoff."""
from bisect import bisect_right
from collections.abc import Mapping
import math


DEFAULT_BIN_EDGES = tuple(index / 10 for index in range(11))
_SCORE_SCALE_BITS = 1074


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


def _target_shares(weights):
    if not isinstance(weights, Mapping):
        raise ValueError("target weights must map cohort names to weights")
    positive = {}
    for cohort, weight in weights.items():
        if not isinstance(cohort, str) or not cohort:
            raise ValueError("target cohort must be a nonempty string")
        try:
            weight = float(weight) if type(weight) in (int, float) else math.nan
        except OverflowError:
            raise ValueError("target weights must be finite nonnegative numbers") from None
        if not math.isfinite(weight) or weight < 0:
            raise ValueError("target weights must be finite nonnegative numbers")
        if weight > 0:
            positive[cohort] = weight
    if not positive:
        raise ValueError("at least one target weight must be positive")
    largest = max(positive.values())
    scaled = {cohort: positive[cohort] / largest for cohort in sorted(positive)}
    total = math.fsum(scaled.values())
    return {cohort: weight / total for cohort, weight in scaled.items()}


def _collect_calibration(batches, shares, edges):
    """Accumulate exact binary64 score sums and integer label counts per cell."""
    cells = [{} for _ in range(len(edges) - 1)]
    for batch in batches:
        for row in batch:
            label, cohort = row.label, row.cohort
            if label is None or cohort not in shares:
                continue
            score = row.score
            if type(score) not in (float, int) or not 0 <= score <= 1:
                raise ValueError("score must be a probability")
            if type(label) is not int or label not in (0, 1):
                raise ValueError("label must be binary")
            index = bisect_right(edges, score, hi=len(cells)) - 1
            cell = cells[index].get(cohort)
            if cell is None:
                cell = cells[index][cohort] = [0, 0, 0]
            numerator, denominator = score.as_integer_ratio()
            cell[0] += numerator << (_SCORE_SCALE_BITS + 1 - denominator.bit_length())
            cell[1] += 1
            cell[2] += label
    return cells


def _calibration_period(cells, shares):
    missing = [cohort for cohort in shares if cohort not in cells]
    if missing:
        return {"coverage": math.fsum(shares[cohort] for cohort in cells),
                "missing_cohorts": missing, "mean_score": None,
                "positive_rate": None, "gap": None}
    mean_score = math.fsum(shares[cohort] * (score_sum / (count << _SCORE_SCALE_BITS))
                           for cohort, (score_sum, count, _) in cells.items())
    positive_rate = math.fsum(shares[cohort] * (positives / count)
                              for cohort, (_, count, positives) in cells.items())
    return {"coverage": 1.0, "missing_cohorts": [], "mean_score": mean_score,
            "positive_rate": positive_rate, "gap": mean_score - positive_rate}


def compare_calibration(first_batches, second_batches, target_weights, *, bin_edges=DEFAULT_BIN_EDGES):
    """Compare two iterables of Row batches using a fixed cohort mix in every bin."""
    try:
        edges = tuple(bin_edges)
    except TypeError:
        raise ValueError("bin edges must be a sequence of probabilities") from None
    if (len(edges) < 2 or edges[0] != 0 or edges[-1] != 1
            or any(type(edge) not in (int, float) or not 0 <= edge <= 1 for edge in edges)
            or any(lower >= upper for lower, upper in zip(edges, edges[1:]))):
        raise ValueError("bin edges must increase strictly from 0 to 1")
    shares = _target_shares(target_weights)
    first_cells = _collect_calibration(first_batches, shares, edges)
    second_cells = _collect_calibration(second_batches, shares, edges)
    bins = []
    for index, (first, second) in enumerate(zip(first_cells, second_cells)):
        first = _calibration_period(first, shares)
        second = _calibration_period(second, shares)
        delta = (second["gap"] - first["gap"] if first["gap"] is not None
                 and second["gap"] is not None else None)
        bins.append({"lower": edges[index], "upper": edges[index + 1],
                     "upper_inclusive": index == len(first_cells) - 1,
                     "first": first, "second": second, "delta": delta})
    return {"target_shares": shares, "bins": bins}
