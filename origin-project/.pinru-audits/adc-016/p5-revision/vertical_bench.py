"""Vertical-training protocol probes with an independent complete-row comparator."""
from dataclasses import dataclass
from fractions import Fraction
import json
import math
import random

from witnesses import timed


@dataclass(frozen=True)
class Score:
    version: int
    parts: tuple


class Owner:
    def __init__(self, values):
        self.values = values

    def score(self, version, orders, model):
        return {key: Score(version, tuple(x * weight for x,weight in zip(self.values[key],model)))
                for key in orders if key in self.values}

    def gradients(self, version, residual):
        result = [[], []]
        for key, (expected, value) in residual.items():
            if expected != version:
                raise ValueError("mixed frozen feature version")
            for values, raw in zip(result,self.values[key]):
                values.append(value * raw)
        return tuple(math.fsum(v) for v in result)


def probability(value):
    if value >= 0:
        return 1 / (1 + math.exp(-value))
    small = math.exp(value)
    return small / (1 + small)


def assemble(messages, labels, version):
    residuals = [{} for _ in messages]
    for sample,y in labels.items():
        contributions = [queue.get(sample) for queue in messages]
        for score in contributions:
            if score is not None and score.version != version:
                raise ValueError("mixed frozen feature version")
        total = math.fsum(value for score in contributions if score is not None for value in score.parts)
        delta = probability(total) - y
        for i, score in enumerate(contributions):
            if score:
                residuals[i][sample] = (version,delta)
    return residuals


def vertical(local, labels, weights, version):
    scores = [owner.score(version,labels.keys(),old) for owner,old in zip(local,weights)]
    residual = assemble(scores,labels,version)
    return tuple(owner.gradients(version,values) for owner,values in zip(local,residual))


def complete_row(raw, labels, weights):
    contributions = [[[],[]] for _ in raw]
    for row,y in labels.items():
        data = [part.get(row) for part in raw]
        total=math.fsum(x*w for values,old in zip(data,weights) if values is not None
                        for x,w in zip(values,old))
        delta=probability(total)-y
        for i, values in enumerate(data):
            if values is not None:
                for result, value in zip(contributions[i],values):
                    result.append(delta*value)
    return tuple(tuple(math.fsum(result) for result in part) for part in contributions)


def main():
    rng = random.Random(16)
    labels = {n:rng.randrange(2) for n in range(8000)}
    raw = [{n:(rng.randrange(-10,11)/8,rng.randrange(-10,11)/8)
            for n in labels if n%13!=i} for i in range(7)]
    local = [Owner(d) for d in raw]
    weights = [(0.5, -0.25)]*7
    expected = complete_row(raw,labels,weights)
    assert vertical(local,labels,weights,16)==expected
    try:
        assemble([{1:Score(7,(3,))},{1:Score(6,(2,))}],{1:0},7)
    except ValueError as error:
        mismatch=str(error)
    else:
        raise AssertionError("accepted mixed feature revisions")
    strong = 2.0**200
    old = math.fsum([strong+1,3,-strong])
    correct = math.fsum([strong,1,3,-strong])
    assert old==3 and correct==4
    print(json.dumps({"one_row_per_owner_messages":timed(lambda:vertical(local,labels,weights,16)),
                      "co_located_oracle":timed(lambda:complete_row(raw,labels,weights)),
                      "mixed_gate_error":mismatch,"cancellation":[old,correct],
                      "owner_count":len(local),"labels":len(labels),"missing_at_owner":"explicit fixture absence"
                      },indent=2))


if __name__=="__main__":
    main()
