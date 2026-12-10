"""Independent exhaustive verifier of the three final isolated solvers."""
import itertools
import json
import math
import random
import sys
from functools import lru_cache
from types import SimpleNamespace

from alignlab import kernel

CASE = sys.argv[1]
rng = random.Random(70123)
checked = 0
max_error = 0.


@lru_cache(maxsize=None)
def paths(n, vocab, labels):
    valid=[]
    for path in itertools.product(range(vocab),repeat=n):
        groups=tuple((key,len(tuple(group))) for key,group in itertools.groupby(path))
        if tuple(k for k,_ in groups if k)==labels:
            valid.append((path,groups))
    return valid


def logsum(values):
    peak=max(values,default=-math.inf)
    if peak==-math.inf:
        return peak
    return peak+math.log(math.fsum(math.exp(v-peak) for v in values))


def compare(a,b):
    global max_error,checked
    checked+=1
    if a is None:
        assert b==-math.inf, (a,b)
    else:
        delta=abs(float(a)-b)
        if not delta:
            return
        if float(a)==b:
            return
        assert delta<=1e-10,(a,b,delta)
        max_error=max(max_error,delta)


def risk_query(logits, labels, thresholds, vocab=None):
    result=kernel.blank_run_risk(logits,labels,thresholds,vocab=vocab)
    if not isinstance(result,dict):
        return result
    output=[]
    for row in result["thresholds"]:
        source=("not_reached","before_first","between","after_last","no_target")
        target=("no_hit","leading","internal","trailing","all_blank")
        categories={key:row[alias] for key,alias in zip(target,source)} if result["feasible"] else None
        risk=math.fsum(categories[key]["probability"] for key in target[1:]) if categories else None
        output.append(dict(feasible=result["feasible"],categories=categories,hit_probability=risk))
    return output


def pair_query(logits, labels, qs, vocab=None):
    if hasattr(kernel,"align_pairs"):
        return kernel.align_pairs(logits,labels,qs,vocab=vocab)
    result=kernel.pair_check(logits,labels,qs,vocab=vocab)
    rows=[]
    for row in result:
        reason=None if getattr(row,"first_possible",getattr(row,"condition_possible",False)) else "first_event_impossible"
        if not row.feasible:
            reason="infeasible_alignment"
        rows.append(SimpleNamespace(reason=reason,log_probabilities=row.log_probabilities,
                                    log_second_given_first=getattr(row,"log_second_given_first",getattr(row,"log_conditional_probability",None))))
    return SimpleNamespace(feasible=result[0].feasible,results=rows)


def main():
    for _ in range(144):
        n=rng.randint(0,7)
        vocab=rng.randint(2,4)
        labels=tuple(rng.randint(1,vocab-1) for _ in range(rng.randint(0,4)))
        logits=tuple(tuple(rng.randrange(-800,801)/2 for _ in range(vocab)) for _ in range(n))
        valid=[(p,g,math.fsum(logits[t][k] for t,k in enumerate(p))) for p,g in paths(n,vocab,labels)]
        den=logsum([w for _,_,w in valid])
        if CASE=="gen-04":
            thresholds=tuple(range(1,n+3))
            actual=risk_query(logits,labels,thresholds,vocab=vocab)
            risk=[]
            for th,row in zip(thresholds,actual):
                assert row["feasible"]==bool(valid)
                if not valid:
                    continue
                ref={}
                for _,groups,w in valid:
                    seen=0
                    category="no_hit"
                    for sym,count in groups:
                        if sym:
                            seen+=1
                        elif count>=th:
                            category=tuple(row["categories"])[(4 if not labels else 1 if not seen else 3 if seen==len(labels) else 2)]
                            break
                    ref.setdefault(category,[]).append(w)
                for key,cat in row["categories"].items():
                    compare(cat["log_probability"],logsum(ref.get(key,[]))-den)
                risk.append(row["hit_probability"])
            assert all(right<=left+1e-10 for left,right in zip(risk,risk[1:]))
        elif CASE=="gen-06" and labels:
            qs=[]
            for i,j in itertools.product(range(len(labels)),repeat=2):
                a,b=sorted((rng.randrange(n+1),rng.randrange(n+1)))
                c,d=sorted((rng.randrange(n+1),rng.randrange(n+1)))
                qs.extend(((i,a,b,j,c,d),(j,c,d,i,a,b)))
            result=pair_query(logits,labels,qs,vocab=vocab)
            assert result.feasible==bool(valid)
            for (i,a,b,j,c,d),row in zip(qs,result.results):
                if not valid:
                    assert row.reason=="infeasible_alignment"
                    continue
                ref=[[] for _ in range(4)]
                for _,groups,w in valid:
                    t=0
                    starts=[]
                    for sym,count in groups:
                        if sym:
                            starts.append(t)
                        t+=count
                    k=int(a<=starts[i]<b)+2*int(c<=starts[j]<d)
                    ref[k].append(w)
                for k,cell in enumerate(row.log_probabilities):
                    compare(cell,logsum(ref[k])-den)
                cond=logsum(ref[1]+ref[3])
                if cond==-math.inf:
                    assert row.reason=="first_event_impossible"
                else:
                    compare(row.log_second_given_first,logsum(ref[3])-cond)
        elif CASE=="feature-05":
            result=kernel.align(logits,labels,vocab=vocab,durations=True)
            assert result.feasible==bool(valid)
            if not valid:
                continue
            duration_rows=(result.duration_log_probs if hasattr(result,"duration_log_probs") else
                           tuple(row[1:] for row in result.duration_log_posterior))
            for i,row in enumerate(duration_rows):
                ref={}
                for _,groups,w in valid:
                    duration=tuple(v for k,v in groups if k)[i]
                    ref.setdefault(duration,[]).append(w)
                for duration,value in enumerate(row,1):
                    compare(value,logsum(ref.get(duration,[]))-den)
    print(json.dumps(dict(case=CASE,random_rows=144,compared=checked,max_error=max_error)))


def hard():
    high=float.fromhex("0x1.fffffffffffffp+1023")
    logits=((0.,high),(0.,high),(0.,high))
    # Cost high produces a representable very negative log; cost twice high requires an extended log.
    logits=(( -high,high),)*3
    if CASE=="gen-04":
        print(json.dumps(dict(case=CASE,extended=risk_query(logits,(1,),[1,2,3]))))
    elif CASE=="gen-06":
        result=pair_query(logits,(1,),[(0,0,1,0,1,2)])
        print(json.dumps(dict(case=CASE,extended=[str(x) for x in result.results[0].log_probabilities])))
    else:
        result=kernel.align(logits,(1,),durations=True)
        returned=(result.duration_log_probs[0] if hasattr(result,"duration_log_probs") else result.duration_log_posterior[0][1:])
        print(json.dumps(dict(case=CASE,extended=[str(x) for x in returned])))


main()
hard()
