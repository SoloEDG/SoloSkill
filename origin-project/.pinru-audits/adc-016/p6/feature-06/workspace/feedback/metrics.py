"""Complete-label evaluation at the selected observation cutoff."""
import math

from .events import validate_weight


_UNIT_BITS = 1074
_SCALE = 1 << _UNIT_BITS


def _units(value):
    """Represent a finite binary64 value (or an integer) exactly in units of 2**-1074."""
    numerator, denominator = value.as_integer_ratio()
    return numerator << (_UNIT_BITS + 1 - denominator.bit_length())


class Scorecard:
    """Maintain reversible loss sums and weighted class mass by score."""

    def __init__(self):
        self.buckets = {}
        self.labelled = self.unlabelled = 0
        self.squared = self.loss = 0

    def update(self, score, label, weight, direction):
        if label is None:
            self.unlabelled += direction
            return
        self.labelled += direction
        self.squared += direction * _units(float((score - label) ** 2))
        probability = score if label == 1 else 1 - score
        self.loss += direction * _units(-math.log(max(probability, 1e-15)))
        if weight:
            bucket = self.buckets.setdefault(score, [0, 0])
            bucket[label] += direction * _units(weight)
            if not any(bucket):
                del self.buckets[score]

    def report(self):
        positive = negative = twice_credit = 0
        for score in sorted(self.buckets):
            tie_negative, tie_positive = self.buckets[score]
            twice_credit += tie_positive * (2 * negative + tie_negative)
            negative += tie_negative
            positive += tie_positive
        return {"labelled": self.labelled, "unlabelled": self.unlabelled,
                "brier": (self.squared / _SCALE) / self.labelled if self.labelled else None,
                "log_loss": (self.loss / _SCALE) / self.labelled if self.labelled else None,
                "auc": twice_credit / (2 * positive * negative) if positive and negative else None}


def evaluate(rows, scores):
    rows, scores = list(rows), list(scores)
    if len(rows) != len(scores):
        raise ValueError("prediction count mismatch")
    card = Scorecard()
    for row, score in zip(rows, scores):
        if not 0 <= score <= 1:
            raise ValueError("score must be a probability")
        weight = getattr(row, "weight", 1)
        validate_weight(weight)
        card.update(score, row.label, weight, 1)
    return card.report()
