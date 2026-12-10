"""Exact stratified cluster randomization benchmark with integer tail counts."""
import collections
import itertools
import json
import math
import random

import numpy as np

from witnesses import Replay, evaluate, example, timed


def blocks_distribution(blocks):
    distribution = {0:1}
    for values,assigned in blocks:
        local = collections.Counter(sum(group) for group in itertools.combinations(values,assigned))
        following = collections.defaultdict(int)
        for score, count in distribution.items():
            for contribution, multiplicity in local.items():
                following[score+contribution] += count*multiplicity
        distribution = following
    return distribution


def test(blocks, observed):
    result=blocks_distribution(blocks)
    total=math.prod(math.comb(len(values),count) for values,count in blocks)
    center=sum(sum(values)*count*(840//len(values)) for values,count in blocks)
    assert sum(result.values())==total
    extreme=sum(count for score,count in result.items()
                if abs(840*score-center)>=abs(840*observed-center))
    return extreme,total


def modular_test(blocks, observed):
    moduli=[65521,65519,65497,65479,65449,65447]
    total=math.prod(math.comb(len(values),count) for values,count in blocks)
    center=sum(sum(values)*count*(840//len(values)) for values,count in blocks)
    start=0
    hist=[]
    for values,count in blocks:
        local=collections.Counter(sum(group) for group in itertools.combinations(values,count))
        minimum,maximum=min(local),max(local)
        hist.append(np.array([local[score] for score in range(minimum,maximum+1)],dtype=np.int64))
        start+=minimum
    combined=0
    basis=1
    for prime in moduli:
        distribution=np.array([1],dtype=np.int64)
        for local in hist:
            distribution=np.convolve(distribution,local)%prime
        cut=[abs(840*(start+k)-center)>=abs(840*observed-center)
             for k in range(len(distribution))]
        residue=int(distribution[cut].sum())%prime
        correction=(residue-combined)*pow(basis,-1,prime)%prime
        combined+=correction*basis
        basis*=prime
    assert basis > total
    return combined,total


def main():
    baseline = Replay(example()).rows(40)
    # Exactly the same cluster payoff can be logged as two components. The model
    # evaluator consumes each row as a fresh label and changes the apparent error.
    groups = [[2,0],[-1,0]]
    test_blocks = [(group,1) for group in groups]
    assert test(test_blocks,2)==(2,4)
    rng=random.Random(16)
    blocks=[([rng.randrange(-30,31) for _ in range(8)],3) for _ in range(16)]
    observed=sum(sum(values[:count]) for values,count in blocks)
    exact=test(blocks,observed)
    assert modular_test(blocks,observed)==exact
    assert exact[1] > 2**64
    rounded=float(exact[0]/exact[1])
    print(json.dumps({
        "ordinary_metrics":evaluate(baseline,[r.score for r in baseline]),
        "two_blocks_exact":test(test_blocks,2),"raw_assignment_count":exact[1],
        "tail_count":exact[0],"approximate_p":rounded,
        "stratified_exact_reference":timed(lambda:test(blocks,observed)),
        "independent_residue_route":timed(lambda:modular_test(blocks,observed)),
        "workload":"16 strata, 8 clusters, 3 selected per stratum, integer payoff -30…30",
    },indent=2))


if __name__=="__main__":
    main()
