"""Two references for exact randomization when assignment is balanced across strata."""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from itertools import combinations
import json
import random

from witnesses import timed


def catalogs(strata):
    result=[]
    for people, quota in strata:
        result.append(Counter(tuple(map(sum, zip(*combination)))
                              for combination in combinations(people,quota)))
    return result


def fold(factors):
    distribution={(0,0):1}
    for block in factors:
        following=defaultdict(int)
        for (x,y),count in distribution.items():
            for (a,b), multiplicity in block.items():
                following[(x+a,y+b)]+=count*multiplicity
        distribution=following
    return distribution


def filter_full(factors, lower, upper, cutoff, center):
    total=0
    tails=0
    for (point, balance), multiplicity in fold(factors).items():
        if lower<=balance<=upper:
            total+=multiplicity
            if abs(point-center)>=cutoff:
                tails+=multiplicity
    return tails,total


def filter_join(factors, lower, upper, cutoff, center):
    pivot=len(factors)//2
    left = fold(factors[:pivot])
    right = fold(factors[pivot:])
    groups=defaultdict(list)
    for (point, balance), count in right.items():
        groups[balance].append((point,count))
    index={}
    for balance, pairs in groups.items():
        scores=[]
        prefix=[0]
        for point,count in sorted(pairs):
            scores.append(point)
            prefix.append(prefix[-1]+count)
        index[balance]=scores,prefix
    total=0
    tails=0
    for (point,balance), count in left.items():
        low,high = center-point-cutoff,center-point+cutoff
        for paired in range(lower-balance,upper-balance+1):
            if paired not in index:
                continue
            scores,prefix=index[paired]
            total += count*prefix[-1]
            middle = prefix[bisect_left(scores,high)]-prefix[bisect_right(scores,low)] if cutoff>0 else 0
            tails += count*(prefix[-1]-middle)
    return tails,total


def main():
    strata=[([(0,-2),(1,2)],1), ([(0,-2),(1,2)],1)]
    factors=catalogs(strata)
    assert filter_full(factors,0,0,1,0)==(2,2)
    assert filter_join(factors,0,0,1,0)==(2,2)
    assert filter_full(factors,-4,4,1,0)==(3,4)
    assert filter_full(factors,1,1,1,0)==(0,0)
    rng=random.Random(16)
    strata=[([(rng.randrange(-8,9),rng.randrange(-2,3)) for _ in range(8)],3) for _ in range(16)]
    factors=catalogs(strata)
    whole=filter_full(factors,-1,1,26,0)
    split=filter_join(factors,-1,1,26,0)
    assert whole==split and whole[1]>2**64
    print(json.dumps({"minimum_case_unconditional":[3,4],"minimum_case_conditional":[2,2],
                      "support_missing_case":[0,0],"same_exact_large_workload":whole,
                      "global_reference":timed(lambda:filter_full(factors,-1,1,26,0)),
                      "conditional_join_reference":timed(lambda:filter_join(factors,-1,1,26,0)),
                      "size":"16 strata; 8 candidates choose 3; payoff -8…8, balance -2…2",
                     },indent=2))


if __name__=="__main__":
    main()
