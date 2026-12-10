"""External evidence only. Baseline observations and small semantic oracles, not solver changes."""
import bisect
import csv
from dataclasses import replace
from fractions import Fraction
import gzip
import io
import json
import math
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time
import tracemalloc

ROOT=Path("/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-016")
sys.path.insert(0,str(ROOT))
from feedback.events import encode, EventReader
from feedback.metrics import evaluate
from feedback.replay import Replay
from feedback.training import Model, train_step, vector
from feedback.workload import example, generate

IDS=("gen-01","gen-02","gen-03","gen-04","gen-05","gen-06",
     "feature-01","feature-02","feature-03","feature-04","feature-05","feature-06")


def cli(args,data):
    p=subprocess.run([sys.executable,"-m","feedback",*args],input=data,cwd=ROOT,capture_output=True)
    return {"exit":p.returncode,"stdout":p.stdout.decode().splitlines(),"stderr":p.stderr.decode()}


def native(args,data):
    p=subprocess.run(["build/feedback-native",args],input=data,text=True,cwd=ROOT,capture_output=True)
    assert p.returncode==0,p.stderr
    return p.stdout.splitlines()


def measure(run):
    first=run()
    samples=[]
    for _ in range(7):
        start=time.perf_counter_ns()
        final=run()
        samples.append(time.perf_counter_ns()-start)
        assert final==first
    tracemalloc.start()
    try:
        run()
        _,peak=tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return {"median_ns":statistics.median(samples),"samples_ns":samples,"python_peak_bytes":peak}


def late_feature():
    return dict(example()[0],id="p-late",effective=8,seen=18,value=99)


def frozen_data():
    return Replay(generate(8000)).rows(8100)


def group_reference(rows):
    groups={}
    for row in rows:
        groups.setdefault(row.group,[]).append(row)
    out=[]
    for group, members in groups.items():
        if any(row.label is None for row in members) or not any(row.label==1 for row in members):
            continue
        # Uniform distribution across accepted positives in each complete group.
        out.append((group, len(members), sum(row.label for row in members), math.log(len(members))))
    return out


def group_update(rows):
    model=Model()
    groups={}
    for row in rows:
        groups.setdefault(row.group,[]).append(row)
    losses=[]
    gradients={}
    feature_rows=0
    for candidates in groups.values():
        positives=sum(x.label==1 for x in candidates)
        if not positives or any(x.label is None for x in candidates):
            continue
        sparse=[vector(row) for row in candidates]
        logits=[math.fsum(values[k]*model.weights.get(k,0) for k in values) for values in sparse]
        maximum=max(logits)
        terms=[math.exp(value-maximum) for value in logits]
        denominator=math.fsum(terms)
        losses.append(maximum+math.log(denominator)-
                      math.fsum(x for x,r in zip(logits,candidates) if r.label==1)/positives)
        for row, features, value in zip(candidates,sparse,terms):
            coefficient=value/denominator-(1/positives if row.label==1 else 0)
            for key,feature in features.items():
                gradients.setdefault(key,[]).append(coefficient*feature)
        feature_rows+=len(candidates)
    return (math.fsum(losses)/len(losses) if losses else None,
            tuple((key, math.fsum(terms)/len(losses)) for key,terms in sorted(gradients.items())),
            feature_rows)


def rows_from_pairs(version, query):
    return max((v for v in version if v[0]==query[0] and v[1]<=query[1] and v[2]<=query[2]),
               default=(0,0,0,None), key=lambda v:v[1:])


def join_load(count=6000):
    rng=random.Random(16)
    data=[(0 if i%3 else i%64,i//3,i//3+rng.randrange(201),i) for i in range(count)]
    requests=[(0 if i%3 else i%65,i//3,i//3+100) for i in range(count)]
    return data,requests


def grouped_hist(versions):
    groups={}
    for entity,time,seen,index in versions:
        groups.setdefault(entity,[]).append((entity,time,seen,index))
    return groups


def join_reference(versions, queries):
    grouped=grouped_hist(versions)
    return [rows_from_pairs(grouped.get(q[0],()),q)[-1] for q in queries]


def standings(rows):
    return [row.sample for row in rows]


def brier(rows):
    return evaluate(rows,[row.score for row in rows])["brier"]


def horizon_reference(observations, horizon):
    # Compensated exact arithmetic for hand-verifiable independent strata.
    by_group={}
    for elapsed, outcome, risk_score, cohort in observations:
        by_group.setdefault(cohort,[]).append((elapsed,outcome,risk_score))
    score_sum=Fraction(0)
    n=0
    for data in by_group.values():
        alive=len(data)
        support=Fraction(1)
        for elapsed in sorted(set(x[0] for x in data)):
            events=[row for row in data if row[0]==elapsed]
            if elapsed<=horizon:
                score_sum+=sum(((1-score)**2/support for _,tag,score in events
                                if tag=="event"), Fraction(0))
            if elapsed>=horizon:
                score_sum+=sum((score**2/support for time,tag,score in data
                               if time>horizon or (time==horizon and tag!="event")), Fraction(0))
                break
            at_censor=sum(tag=="censor" for _,tag,_ in events)
            after_event=alive-sum(tag=="event" for _,tag,_ in events)
            if at_censor==after_event and at_censor:
                return None
            if after_event:
                support*=Fraction(after_event-at_censor,after_event)
            alive-=len(events)
        n+=len(data)
    return score_sum/n if n else None


def standardize(samples):
    bins={}
    for cohort, score, label in samples:
        key=(cohort, min(9,int(score*10)))
        predictions,outcomes=bins.setdefault(key,([],[]))
        predictions.append(score)
        outcomes.append(label)
    result={}
    for bucket in range(10):
        groups=[bins.get((name,bucket)) for name in ("east","west")]
        if any(item is None for item in groups):
            result[bucket]=None
            continue
        result[bucket]=math.fsum(math.fsum(p-y for p,y in zip(*item))/len(item[0])
                                  for item in groups)/2
    return result


def weighted_auc(rows):
    positives=[(score,weight) for score,label,weight in rows if label==1]
    negatives=[(score,weight) for score,label,weight in rows if label==0]
    denominator=sum(w for _,w in positives)*sum(w for _,w in negatives)
    return (Fraction(sum(wa*wb*(2 if a>b else 1 if a==b else 0)
                         for a,wa in positives for b,wb in negatives),2*denominator)
            if denominator else None)


def window_reference(versions, requests):
    # Business rules at one cutoff: suppress revisions with later publication,
    # then leave out the requesting group from the fixed effective interval.
    grouped=grouped_hist(versions)
    result=[]
    for entity,end,excluded in requests:
        active={}
        for _,effective,group,value in grouped.get(entity,()):
            if end-64 < effective <= end:
                active[(effective,group)]=value
        values=sorted(value for (_,group),value in active.items()
                      if group!=excluded and value is not None)
        result.append(values[(len(values)-1)//2] if values else None)
    return result


def csv_reference(raw):
    stream=io.TextIOWrapper(io.BytesIO(raw),encoding="utf-8",newline="")
    return [tuple(row) for row in csv.reader(stream,strict=True)]


def projection_reference(record):
    # Full-object semantic reference intentionally materializes large ignored fields.
    reader=EventReader(len(record))
    result=[{k:x[k] for k in ("type","id","entity","value")} for x in reader.feed(record)]
    reader.finish()
    return result


def sample_reference(population, count, seed):
    rng=random.Random(seed)
    remaining=dict(population)
    outcome=[]
    for _ in range(min(count,len(remaining))):
        total=sum(remaining.values())
        draw=rng.randrange(total)
        for key,weight in remaining.items():
            if draw < weight:
                outcome.append((key,weight,total))
                del remaining[key]
                break
            draw-=weight
    return outcome


def print_report(probe):
    print(json.dumps(probe,ensure_ascii=False, default=str, indent=2))


def baseline():
    raw=encode(example())
    recent=Replay(example()).rows(20)
    model=Model()
    training=train_step(model,recent,3)
    csvdata=b'"x\r\ny",2\r\n"y""z",3\r\n'
    labels=Replay(example()).rows(40)
    near=Replay(example()+[late_feature()]).rows(20)
    large=encode([dict(example()[0],debug="。"*(400000))])
    report={
        "gen-01":{"entry":"train --workers 3","actual":training,"group_members":[(x.group,x.label) for x in recent]},
        "gen-02":{"entry":"replay --chunk 1","actual":cli(["replay","--chunk","1"],gzip.compress(raw))},
        "gen-03":{"entry":"replay --cutoff 20","feature_at_prediction":near[0].feature,
                  "native":native("lookup","2 2\n0 4 4 1\n0 8 18 2\n0 10\n0 12\n")},
        "gen-04":{"entry":"native rank","sample":native("rank","4 3\n10 8\n10 8\n11 1\n12 1\n")},
        "gen-05":{"entry":"metrics","before_maturity":brier(recent),"after_maturity":brier(labels)},
        "gen-06":{"entry":"metrics","east_heavy":brier([labels[0]]*9+[replace(labels[1],score=0.75)]),
                  "west_heavy":brier([labels[0]]+[replace(labels[1],score=0.75)]*9),
                  "cohort_conditioned":False},
        "feature-01":{"entry":"train_step","zero_bias_gradient_but_terms_nonzero":model.accumulation[0]},
        "feature-02":{"entry":"train_step","before":dict(model.weights),
                      "history":train_step(model,recent,3),"after":dict(model.weights)},
        "feature-03":{"entry":"replay --chunk 1","actual":cli(["replay","--chunk","1"],csvdata)},
        "feature-04":{"entry":"replay --chunk 4096","bytes":len(large),
                      "actual":cli(["replay","--chunk","4096"],large)},
        "feature-05":{"entry":"native lookup","one_version_only":native("lookup","3 1\n0 7 7 1\n0 8 8 2\n0 9 9 3\n0 9\n")},
        "feature-06":{"entry":"metrics","same_brier_different_ranking": [
            evaluate(labels[:2],[0.5,0.5]), evaluate(labels[:2],[0.625,math.sqrt(0.5-0.375**2)])]},
    }
    print_report(report)


def followup():
    rows=frozen_data()
    raw=encode(example())
    piece=gzip.compress(raw)
    damaged=bytearray(piece)
    damaged[-8]^=1
    try:
        gzip.decompress(bytes(damaged)+piece)
    except gzip.BadGzipFile as e:
        crc=str(e)
    inflated=encode([dict(example()[0],note="x"*24576) for _ in range(342)])
    expanded=gzip.compress(inflated)
    large=encode([dict(example()[0],debug="。"*(2800000))])
    versions,queries=join_load(3000)
    weights=[(i,1+(100 if i%41==0 else i%7)) for i in range(20000)]
    extended=[(0,i//3,i%5,None if i%17==0 else i%103) for i in range(7000)]
    window_queries=[(0,i//3,i%5) for i in range(6000)]
    samples=[("east" if i%10 else "west",r.score, r.label or 0) for i,r in enumerate(rows)]
    horizon=[(1,"event",Fraction(3,4),"e"),(2,"censor",Fraction(1,2),"e"),
             (4,"event",Fraction(1,4),"e"),(8,"censor",Fraction(1,4),"e")]
    scored=[(i%17,(i//17)%2,1+i%5) for i in range(1500)]
    csv_raw=b'"South\r\nwest",2\r\n"literal "" quote",3\r\n'*8000
    def moment():
        return math.fsum((0.5-r.label)**2 for r in rows if r.label is not None)
    def dense_advance():
        weights={i:0.25 for i in range(65536)}
        frozen=frozenset(range(100,10000))
        for tick in range(20):
            for key in weights:
                if not (6<=tick<12 and key in frozen):
                    weights[key]*=0.99
        return weights[100]
    def partition():
        model=Model(weights={0:1,1:0.01})
        return train_step(model,rows,workers=7)["loss"]

    # Compare only the same reference scope recorded in each evidence row.
    report={
        "gen-01":{"groups":len(group_reference(rows)),"incomplete_groups":len(set(r.group for r in rows))-len(group_reference(rows)),
                  "counterexample":group_reference(Replay(example()).rows(20)),
                  "whole_group_reference":measure(lambda:group_update(rows))},
        "gen-02":{"broken_member":crc,"independent_member_samples":len(list(Replay(example()).rows(40))),
                  "members":1,"expanded_payload_bytes":len(inflated),"gzip_bytes":len(expanded),
                  "inflate_only":measure(lambda:gzip.decompress(expanded))},
        "gen-03":{"same_domain_one_cutoff_miss":rows_from_pairs([(0,4,4,1),(0,8,18,2)],(0,10,10))[-1],
                  "rows":len(queries),"versions":len(versions),
                  "same_semantic_scan":measure(lambda:join_reference(versions,queries))},
        "gen-04":{"distribution":sample_reference([(1,9),(2,1),(3,1)],3,16),"candidate_count":len(weights),
                  "number_draws":256,"same_semantic_sequential_draw":measure(lambda:sample_reference(weights,256,16))},
        "gen-05":{"horizon_3":horizon_reference(horizon,3),"tie_horizon_4":horizon_reference(horizon,4),
                  "no_support":horizon_reference(horizon[:2],3),"baseline_metrics":measure(lambda:brier(rows))},
        "gen-06":{"east_reference":standardize([("east",0.75,1)]*9+[("west",0.75,0)]),
                  "west_reference":standardize([("east",0.75,1)]+[("west",0.75,0)]*9),
                  "fixed_population":measure(lambda:standardize(samples))},
        "feature-01":{"small_diagonal":Fraction(1,4),"opposite_terms":0,"bias_moment_total":moment(),
                      "baseline_train_one_step":measure(partition)},
        "feature-02":{"resumed_weight_after_dense_reference":dense_advance(),
                      "reference":measure(dense_advance),"frozen_from":6,"frozen_until":12,"steps":20},
        "feature-03":{"reference_head":csv_reference(csv_raw)[:2],
                      "bytes":len(csv_raw),"whole_file":measure(lambda:csv_reference(csv_raw))},
        "feature-04":{"bytes":len(large),"reference":projection_reference(large),
                      "full_object":measure(lambda:projection_reference(large))},
        "feature-05":{"revisions":[window_reference([(0,8,1,7),(0,9,2,9),(0,8,1,None)],[(0,9,2)])[0]],
                      "same_semantic_window_sort":measure(lambda:window_reference(extended,window_queries)),
                      "events":len(extended),"requests":len(window_queries)},
        "feature-06":{"ties_and_flip":[weighted_auc([(1,1,2),(1,0,3),(2,0,1)]),
                                      weighted_auc([(1,1,2),(1,0,3),(2,1,1)])],
                      "pairwise_reference":measure(lambda:weighted_auc(scored)),"sample_count":len(scored)},
    }
    print_report(report)


if __name__=="__main__":
    {"baseline":baseline,"followup":followup}[sys.argv[1]]()
