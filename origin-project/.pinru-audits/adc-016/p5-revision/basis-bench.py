"""Compare two representations for gradient history under normalization updates."""
import json
from fractions import Fraction
import math
import random

from witnesses import timed


def condensed(rows, anchor):
    bias2 = 0
    centered2 = 0
    cross = 0
    for b, x in rows:
        delta = x - anchor*b
        bias2 += b*b
        centered2 += delta*delta
        cross += delta*b
    return bias2, centered2, cross


def transform_raw(rows, center, scale):
    return sum(b*b for b,x in rows), Fraction(sum((x-center*b)**2 for b,x in rows),scale*scale)


def transform_condensed(moments, anchor, center, scale):
    bias2, centered2, cross = moments
    shift = anchor-center
    return bias2, Fraction(centered2+2*shift*cross+shift*shift*bias2,scale*scale)


def main():
    history1 = [(1,1),(1,1)]
    history2 = [(1,-1),(1,-1)]
    assert transform_raw(history1,0,1)==transform_raw(history2,0,1)==(2,2)
    new1 = transform_raw(history1,1,1)
    new2 = transform_raw(history2,1,1)
    assert new1==(2,0) and new2==(2,8)

    old_center = 1 << 40
    near=[(1,old_center+1),(1,old_center-1)]
    # Direct subtraction of the raw second moments in binary64 loses both units.
    squares = math.fsum(float(u)*float(u) for _,u in near)
    linear = math.fsum(float(u) for _,u in near)
    unstable = squares-2*old_center*linear+2*float(old_center)**2
    assert unstable==0 and transform_raw(near,old_center,1)[1]==2

    rng = random.Random(16)
    steps = []
    for _ in range(32768):
        b=rng.randrange(-127,128)
        steps.append((b,old_center*b+rng.randrange(-32768,32769)))
    axes = [(old_center+n*53, 1+n*2) for n in range(16)]
    summary = condensed(steps,old_center)
    a = lambda:[transform_raw(steps,m,s) for m,s in axes]
    b = lambda:[transform_condensed(summary,old_center,m,s) for m,s in axes]
    assert a()==b()
    print(json.dumps({"old_diagonals":[2,2],"new_slope_moments":[new1[1],new2[1]],
                      "raw_binary64_lost_moment":unstable,"exact_near_constant":2,
                      "history":len(steps),"renormalizations":len(axes),
                      "history_replay":timed(a),"sealed_summary_update":timed(b),
                      "sealed_summary_build":timed(lambda:condensed(steps,old_center))
                      },default=str,indent=2))


if __name__=="__main__":
    main()
