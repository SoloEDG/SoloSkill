"""Independent exact path response checks for the final gen-05 trial."""
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import groupby, product
import math
import random
import sys

from alignlab.kernel import align, hvp


def path_enumeration(logits, target, direction):
    rational = [tuple(map(Fraction, row)) for row in logits]
    decimal_direction = [tuple(map(Decimal, row)) for row in direction]
    paths = []
    vocab = len(logits[0])
    for row in product(range(vocab), repeat=len(logits)):
        labels = tuple(symbol for symbol, _ in groupby(row) if symbol)
        if labels == target:
            scores = (rational[t][symbol] for t, symbol in enumerate(row))
            directions = (decimal_direction[t][symbol] for t, symbol in enumerate(row))
            paths.append((row, sum(scores), sum(directions)))
    if not paths:
        return None

    def weight(delta):
        if delta < -1000:
            return Decimal(0)
        return (Decimal(delta.numerator) / Decimal(delta.denominator)).exp()

    peak = max(score for _, score, _ in paths)
    weighted = [(row, weight(score - peak), tangent) for row, score, tangent in paths]
    partition = sum(mass for _, mass, _ in weighted)
    mean_tangent = sum(mass * tangent for _, mass, tangent in weighted) / partition
    result = []
    for time, row in enumerate(rational):
        free = [weight(value - max(row)) for value in row]
        total = sum(free)
        mean_free = sum(mass * tangent for mass, tangent in zip(free, decimal_direction[time])) / total
        result.append(tuple(
            free[symbol] * (decimal_direction[time][symbol] - mean_free) / total -
            sum(mass * (tangent - mean_tangent) for path, mass, tangent in weighted
                if path[time] == symbol) / partition
            for symbol in range(vocab)
        ))
    return tuple(result)


def error(actual, expected):
    return max(abs(x - float(y)) for row, oracle in zip(actual, expected) for x, y in zip(row, oracle))


def run():
    with localcontext() as ctx:
        ctx.prec = 200
        rng = random.Random(731)
        feasible_count, max_error = 0, 0.0
        for _ in range(45):
            length = rng.randrange(1, 6)
            vocab = rng.randrange(2, 4)
            labels = tuple(rng.randrange(1, vocab) for _ in range(rng.randrange(4)))
            rows = tuple(tuple(float(rng.randrange(-6, 7)) for _ in range(vocab)) for _ in range(length))
            direction = tuple(tuple(rng.randrange(-8, 9) / 8 for _ in range(vocab)) for _ in range(length))
            result = hvp(rows, labels, direction)
            expected = path_enumeration(rows, labels, direction)
            assert result.feasible == align(rows, labels).feasible == (expected is not None)
            if result.feasible:
                feasible_count += 1
                max_error = max(max_error, error(result.response, expected))
        assert max_error <= 1e-10

        direction = ((0.0, 1.0, 0.0),) + ((0.0, 0.0, 0.0),) * 4
        anchor = ((0.0, 0.0, 0.0),) * 5
        shifted = ((float(2**70),) * 3,) * 5
        labels = (1, 1)
        anchor_result = hvp(anchor, labels, direction)
        assert anchor_result == hvp(shifted, labels, direction)
        assert any(abs(value) > 0.01 for row in anchor_result.response[1:] for value in row)
        uniform = tuple((x, x, x) for x in (1.0, -0.5, 0.0, 1.0, -0.75))
        assert all(value == 0 for row in hvp(shifted, labels, uniform).response for value in row)

        highest = sys.float_info.max
        extreme = ((highest, -highest, -highest),) * 5
        overflowing = hvp(extreme, labels, direction)
        assert math.isinf(align(extreme, labels).loss) and overflowing.feasible
        assert error(overflowing.response, path_enumeration(extreme, labels, direction)) <= 1e-10
        assert any(abs(value) > 0.01 for row in overflowing.response for value in row)

        logits, direction, labels = ((0.0, 80.0),), ((0.0, 1.0),), (1,)
        result = hvp(logits, labels, direction).response[0]
        expected, = path_enumeration(logits, labels, direction)
        assert all(math.isclose(x, float(y), rel_tol=1e-10, abs_tol=0.0) for x, y in zip(result, expected))
        print("independent exhaustive oracle:", {"feasible":feasible_count, "infeasible":45-feasible_count,
              "max_error":max_error, "overflow_response_valid":True, "saturated":result})


if __name__ == "__main__":
    run()
