"""Calibrate missing cost scopes using deterministic references outside the frozen project."""
import gzip
import json
from dataclasses import replace
from fractions import Fraction
import math

from probe import example, encode, Replay, group_update, frozen_data, measure, horizon_reference, standardize, weighted_auc, ROOT


def torn_archive():
    # A valid record in member A depends on the end arriving in member B.
    one,two,three=[encode([event]) for event in example()[:3]]
    split=one.index("上".encode("utf-8"))+1
    first=gzip.compress(one[:split],mtime=0)
    second=gzip.compress(one[split:]+two,mtime=0)
    third=gzip.compress(b"orphaned suffix\n"+three,mtime=0)
    missing=second[:-6]
    assert gzip.decompress(first)+gzip.decompress(second)==one+two
    errors=[]
    for candidate in (missing,second[:-8]+bytes([second[-8]^1])+second[-7:]):
        try:
            gzip.decompress(candidate)
        except (EOFError,gzip.BadGzipFile) as exc:
            errors.append(type(exc).__name__)
    assert len(errors)==2
    following=gzip.decompress(third).split(b"\n",1)[1]
    assert following==three
    return {"lengths":list(map(len,(first,second,third))),"split_uncompressed_offset":split,
            "damaged_member_outcomes":errors,"first_dependency_id":"p0","survives_after_gap":"p2"}


def horizon_load(size):
    return [(1+(i%17), "event" if i%7==0 or i%11==0 else "censor",
             Fraction((i%9)+1,10), "east" if i%3 else "west") for i in range(size)]


def pairing_sequence(data):
    states=list(data)
    points=[]
    for step in range(32):
        index=step*23%len(states)
        score,label,weight=states[index]
        states[index]=((score+1)%17,1-label,weight+1)
        points.append(weighted_auc(states))
    return points


def moment_reference(rows):
    # Simulate many shared fields within each original row.
    positive=math.fsum((0.5-(row.label or 0))**2 for row in rows if row.label is not None)
    data=[(1e8,2,-1e8),(-1e8,-2,1e8)]
    assert math.fsum(math.fsum(pair)**2 for pair in data)==8
    assert math.fsum(term for pair in data for term in pair)**2==0
    return positive


def main():
    rows=frozen_data()
    strata=horizon_load(8000)
    scores=[(i%17,(i//17)%2,1+i%5) for i in range(1500)]
    west=[(r.cohort,r.score,r.label or 0) for r in rows]
    east=[(r.cohort,r.score,1-(r.label or 0)) for r in rows]
    print(json.dumps({
        "gen-01":{"budget_scope":"in-memory independent whole-group loss and gradient; update cost not included",
                  "against_reference":measure(lambda:group_update(rows))},
        "gen-02":{"cross_member":torn_archive()},
        "gen-05":{"exact_8000":str(horizon_reference(strata, 9)),
                  "same_semantic_fraction_reference":measure(lambda:horizon_reference(strata,9))},
        "gen-06":{"two_period_same_items":measure(lambda:(standardize(west),standardize(east)))},
        "feature-01":{"sample_square_reference":moment_reference(rows)},
        "feature-06":{"same_semantic_first_32_updates_1500":measure(lambda:pairing_sequence(scores))},
    },ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
