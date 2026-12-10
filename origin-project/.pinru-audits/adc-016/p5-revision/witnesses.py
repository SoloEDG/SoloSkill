"""Runnable small-case rejection tests for the next round, outside the baseline."""
import gzip
import itertools
import json
import math
from fractions import Fraction as Q
from pathlib import Path
import random
import subprocess
import sys
import time
import statistics

ROOT = Path("/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-016")
sys.path.insert(0, str(ROOT))
from feedback.events import EventReader, encode
from feedback.metrics import evaluate
from feedback.replay import Replay
from feedback.training import Model, train_step
from feedback.workload import example, generate


def cli(args, payload):
    process = subprocess.run([sys.executable, "-m", "feedback", *args], input=payload,
                             cwd=ROOT, check=False, capture_output=True)
    return process.returncode, process.stdout.decode().splitlines(), process.stderr.decode().strip()


def native(mode, wire):
    process = subprocess.run(["build/feedback-native", mode], input=wire,
                             text=True, cwd=ROOT, check=True, capture_output=True)
    return process.stdout.splitlines()


def timed(call, repeats=7):
    first = call()
    samples = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        result = call()
        samples.append(time.perf_counter_ns() - start)
        assert result == first
    return {"median_ns": statistics.median(samples), "samples_ns": samples}


def alias(events, query):
    """Simple exhaustive independent reachability at each exposure time."""
    entity, moment = query
    graph = {}
    for a, b, start, end in events:
        if start <= moment < end:
            graph.setdefault(a, []).append(b)
            graph.setdefault(b, []).append(a)
    seen, frontier = {entity}, [entity]
    while frontier:
        a = frontier.pop()
        for b in graph.get(a, []):
            if b not in seen:
                seen.add(b)
                frontier.append(b)
    return tuple(sorted(seen))


def exact_score(parts):
    return sum((Q(a) * Q(b) for a, b in parts), Q())


def paired_bounds(rows, sides):
    options = []
    for labels in itertools.product((0, 1), repeat=len(rows)):
        if any(y is not None and y != v for (*_, y), v in zip(rows, labels)):
            continue
        for index, quotas in enumerate(sides):
            if any(sum(v for row, v in zip(rows, labels) if row[index] == key) != count
                   for key, count in quotas.items()):
                break
        else:
            diff = sum((a-y)**2-(b-y)**2 for (_, _, a, b, _), y in zip(rows, labels))
            options.append((diff, labels))
    return None if not options else [min(options), max(options)]


def best_shortlist(data, region_cap, stage_cap, size):
    selections = []
    for subset in itertools.combinations(data, size):
        for index, cap in enumerate((region_cap, stage_cap), start=1):
            if any(sum(row[index] == label for row in subset) > slots for label, slots in cap.items()):
                break
        else:
            selections.append((sum(item[3] for item in subset), tuple(sorted(item[0] for item in subset))))
    return max(selections, key=lambda pair: (pair[0], tuple(-v for v in pair[1]))) if selections else None


def linear_normalized(params, normalizer, x):
    intercept, slope = params
    mean, scale = normalizer
    return intercept + slope * (x - mean) / scale


def normalization_witness():
    old = (Q(11), Q(3))
    new = (Q(-17), Q(5))
    params = (Q(3), Q(-3,2))
    tests = list(map(Q, (-21, 0, 56)))
    raw = tuple(linear_normalized(params, old, x) for x in tests)
    accidental = tuple(linear_normalized(params, new, x) for x in tests)
    raw_slope = params[1]/old[1]
    raw_intercept = params[0]-old[0]*raw_slope
    corrected = raw_intercept + new[0]*raw_slope, new[1]*raw_slope
    assert tuple(linear_normalized(corrected, new, x) for x in tests)==raw
    normalized_gradient = [Q(2),Q(4)]
    # Gradients are covectors. The raw slope gradient includes the mean and the
    # feature scale. Accumulating squares in the wrong coordinates loses cross terms.
    old_step = old[0]*normalized_gradient[0]+old[1]*normalized_gradient[1]
    new_step = new[0]*normalized_gradient[0]+new[1]*normalized_gradient[1]
    assert old_step != new_step
    return {"old":raw, "mixed":accidental, "corrected":corrected, "step_old":old_step, "step_new":new_step}


def vertical_witness():
    *_, base_label = example()
    samples = [("a", Q(2)**200), ("b", Q(4))]
    parts = [[samples[0][1], Q(1)], [Q(3)], [-samples[0][1]]]
    local = math.fsum(math.fsum(float(x) for x in group) for group in parts)
    exact = float(sum((sum(group) for group in parts), Q()))
    assert (local, exact) == (3.0, 4.0)
    # Same final sample membership, but an old per-owner feature snapshot cannot
    # be exchanged into a live coordinated step after any gate has closed.
    wrong = sum((sum(group) for group in [parts[0], [Q(-3)], parts[2]]), Q())
    assert wrong != exact
    return {"partitioned_rounded":local,"global_exact":exact,"wrong_snapshot":wrong,
            "owner_label_sample":base_label["sample"]}


def subspace_witness():
    # Rank one support on e0+e1. Device-local projection with only e0 or e1
    # authorizes a globally unsupported cancellation direction.
    global_data = [(Q(1),Q(1)), (Q(-1),Q(-1))]
    unsupported = (Q(1),Q(-1))
    witness = [sum(x*y for x,y in zip(row,unsupported)) for row in global_data]
    assert witness==[0,0]
    devices = [(Q(1),Q()), (Q(),Q(-1))]
    wrong = [sum(x*y for x,y in zip(row,unsupported)) for row in devices]
    assert wrong != witness
    return {"full_projection":witness,"piecewise_without_cross_owner_alignment":wrong}


def dictionary_witness():
    # Same compact code under distinct versions and order of delivery.
    snapshots = {"base": {7:"上海"}, "delta":{7:"苏州"}}
    proposed = [("early","base",7), ("late","delta",7)]
    sealed = {"base","delta"}
    def bind(latest=False):
        return [(i,snapshots["delta" if latest else v][code]) for i,v,code in proposed if v in sealed]
    assert bind() != bind(True)
    return {"pinned":bind(),"global_latest":bind(True),"after_base_withdrawn":
            [(i,snapshots[v][code]) for i,v,code in proposed if v != "base"]}


def projection_witness():
    # Existing identity includes the ignored field, equality uses decoded values.
    f = dict(example()[0], note={"x":"上","y":[1,2]})
    same = dict(example()[0], note={"y":[1,2],"x":"上"})
    different = dict(example()[0], note={"y":[1,3],"x":"上"})
    def replay(events):
        try:
            return len(Replay(events+example()[3:]).rows(20))
        except ValueError as exc:
            return str(exc)
    assert replay([f,same]) == 3
    assert "conflicting" in replay([f,different])
    large = encode([dict(f,note="。"*(2800000))])
    bad_tail = large[:-2]+b",\"note\":false}\n"
    reader = EventReader(len(bad_tail))
    try:
        for head in range(0,len(bad_tail),4096):
            list(reader.feed(bad_tail[head:head+4096]))
    except ValueError as exc:
        assert "duplicate" in str(exc)
        return {"equivalent":replay([f,same]),"conflict":replay([f,different]),
                "failed_after_bytes":len(bad_tail),"late_invalid":str(exc)}
    raise AssertionError("reference validation unexpectedly accepted a late duplicate")


def shadow_witness():
    # Policy sees only the arm actually chosen, and does not have support for
    # the other action on two exposures. A data-derived probability from the
    # matured subset changes the known assignment probability.
    exposures = [(0,Q(1,4),1,True),(1,Q(1,4),1,False),(0,Q(1),1,True),(0,Q(1),0,True)]
    known = [Q(reward)/p for action,p,reward,mature in exposures if action==0 and mature]
    wrong = [Q(reward)/Q(1) for action,p,reward,mature in exposures if action==0 and mature]
    unsupported = sum(p==1 for _,p,_,_ in exposures)
    return {"logged_weighted_total":sum(known),"inferred_from_revealed_total":sum(wrong),
            "no_overlap_for_other_arm":unsupported,"early_members":sum(x[3] for x in exposures)}


def sequential_witness():
    # Null uniforms, exact enumeration. With a Bernoulli(1/2) null and
    # four exposures, "first matured" with positives always faster is biased.
    outcomes = list(itertools.product((0,1),repeat=4))
    by_reveal = sum(max(sequence) for sequence in outcomes)/len(outcomes)
    fixed_exposure = sum(sequence[0] for sequence in outcomes)/len(outcomes)
    assert (by_reveal,fixed_exposure)==(15/16,1/2)
    return {"first_label_is_positive_arrival_order":by_reveal,
            "first_fixed_exposure_is_positive":fixed_exposure,
            "is_exact_enumeration":True}


def main():
    payload = encode(example())
    rows = Replay(example()).rows(20)
    train = cli(["train","--cutoff","20","--workers","3"],payload)
    aliases = [(0,1,0,4),(1,2,0,20),(0,3,0,9),(3,2,5,10)]
    queries = [(0,t) for t in [3,4,5,9,10]]
    a = [(2.0**200,1.0),(1.0,1.0),(-2.0**200,1.0),(2.0**200,1.0)]
    b = [(2.0**200,1.0),(2.0,1.0)]
    assert exact_score(a) < exact_score(b) and float(exact_score(a)) == float(exact_score(b))
    ranks = native("rank",f"2 1\n1 {float(exact_score(a))}\n2 {float(exact_score(b))}\n")
    assert ranks==["1"]
    sample = [("A","X",Q(1,2),Q(1,3),None),("A","Y",Q(1,10),Q(1,2),None),
              ("B","X",Q(3,4),Q(1,2),None),("B","Y",Q(1,2),Q(7,8),None)]
    quotas = [{"A":1,"B":1},{"X":1,"Y":1}]
    bounds = paired_bounds(sample, quotas)
    closed = [(*sample[0][:-1], 1),*sample[1:]]
    after_cutoff = paired_bounds(closed, quotas)
    assert bounds[0][0] < bounds[1][0] and after_cutoff[0][0] == after_cutoff[1][0]
    assert paired_bounds(closed,[{"A":0,"B":1},quotas[1]]) is None
    shortlist = [(0,"A","X",100),(1,"A","Y",97),(2,"B","X",96)]
    assert best_shortlist(shortlist,{"A":1,"B":1},{"X":1,"Y":1},2)==(193,(1,2))
    manufactured = dict(example()[3], entity_id=7, dictionary="d1")
    del manufactured["entity"]

    print(json.dumps({
        "baseline": {
            "gen-01":json.loads(train[1][0])["history"],
            "gen-02":cli(["replay","--chunk","1"],gzip.compress(payload)),
            "gen-03":native("lookup","2 5\n1 0 0 101\n2 0 0 102\n0 3\n0 4\n0 5\n0 9\n0 10\n"),
            "gen-04":ranks,
            "gen-05":evaluate(rows,[r.score for r in rows]),
            "gen-06":evaluate(rows,[r.score for r in rows]),
            "feature-01":train_step(Model(weights={0:3,1:-0.5}),rows,3),
            "feature-02":train_step(Model(),rows,2),
            "feature-03":cli(["replay","--chunk","1"],encode([manufactured])),
            "feature-04":cli(["replay","--chunk","4096"],encode([dict(example()[0],text="x"*2000000)])),
            "feature-05":native("rank","3 2\n0 100\n1 97\n2 96\n"),
            "feature-06":[evaluate(Replay(example()).rows(t),[r.score for r in rows]) for t in (20,40)],
        },
        "semantic_counterexamples": {
            "gen-01":vertical_witness(),
            "gen-03":[(q,alias(aliases,q)) for q in queries],
            "gen-04":{"mathematically_b_wins":str(exact_score(b)-exact_score(a)),
                      "rounded_native_winner":ranks},
            "gen-05":{"before":bounds,"after":after_cutoff,"infeasible":None},
            "gen-06":shadow_witness(),
            "feature-01":normalization_witness(),
            "feature-02":subspace_witness(),
            "feature-03":dictionary_witness(),
            "feature-04":projection_witness(),
            "feature-05":{"ordinary_native":native("rank","3 2\n0 100\n1 97\n2 96\n"),
                          "best_feasible":best_shortlist(shortlist,{"A":1,"B":1},{"X":1,"Y":1},2)},
            "feature-06":sequential_witness(),
        },
    }, ensure_ascii=False,default=str,indent=2))


if __name__ == "__main__":
    main()
