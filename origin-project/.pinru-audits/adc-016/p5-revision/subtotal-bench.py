"""Owner messages contain one subtotal or a certificate, never coordinate-wise terms."""
from fractions import Fraction
import json
import math
import random

from vertical_bench import probability
from witnesses import timed


def local_exact(columns, weights):
    return sum((Fraction.from_float(x)*Fraction.from_float(w)
                for x,w in zip(columns,weights)),Fraction(0))


def local_bounds(columns, weights):
    raw = tuple(x*w for x,w in zip(columns,weights))
    if any(not math.isfinite(x) for x in raw):
        return None
    try:
        subtotal = math.fsum(raw)
        radius = math.fsum(math.ulp(x) for x in (*raw,subtotal))
    except OverflowError:
        return None
    return subtotal,math.nextafter(radius,math.inf)


def exact(row, weights):
    return probability(float(sum((local_exact(x,weights) for x in row if x is not None),Fraction(0))))


def certified(row, weights):
    local = [local_bounds(x,weights) for x in row if x is not None]
    if any(bound is None for bound in local):
        return exact(row,weights),True
    try:
        center = math.fsum(x for x,_ in local)
        radius = math.nextafter(math.fsum([math.ulp(center),*(e for _,e in local)]),math.inf)
        lower = math.nextafter(center-radius,-math.inf)
        upper = math.nextafter(center+radius,math.inf)
    except OverflowError:
        return exact(row,weights),True
    if probability(upper)-probability(lower)>1e-14:
        return exact(row,weights),True
    return probability(center),False


def main():
    weights=(0.5,0.25)
    row=[(2.0**201,4.0), (6.0,0.0),(-2.0**201,0.0)]
    assert certified(row,weights)==(probability(4),True)
    assert probability(math.fsum(math.fsum(x*w for x,w in zip(group,weights)) for group in row))==probability(3)
    rng = random.Random(16)
    rows=[
        [(rng.randrange(-10,11)/8,rng.randrange(-10,11)/8) if i%13!=j else None for j in range(7)]
        for i in range(8000)
    ]
    expected = [exact(data,weights) for data in rows]
    normal = [certified(data,weights) for data in rows]
    error = max(abs(x-y) for x,(y,_) in zip(expected,normal))
    assert error <= 1e-14
    print(json.dumps({"reference_exact_subtotals":timed(lambda:[exact(data,weights) for data in rows]),
                       "certified_with_on_demand_exact":timed(lambda:[certified(data,weights) for data in rows]),
                       "fallbacks_in_regular":sum(x[1] for x in normal),
                       "fallback_when_local_rounding_loses_bit":certified(row,weights),
                       "max_probability_difference":error},indent=2))


if __name__=="__main__":
    main()
