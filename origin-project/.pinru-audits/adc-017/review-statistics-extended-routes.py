"""Check if the two author recurrences can preserve true extended-log offsets."""
from decimal import Decimal as D, localcontext
from pathlib import Path
import json
import runpy

here=Path(__file__).resolve().parent
b=runpy.run_path(here/"statistical-alternatives.py")
b=b["context"].__globals__
a=b["model"]
neg=D("-Infinity")


def combine(a,b):
    a,b=max(a,b),min(a,b)
    return a if b==neg else a+(1+D(b-a).exp()).ln()


def add(records,key,weight):
    records[key]=combine(records.get(key,neg),weight)


def fold(weights):
    total=neg
    for weight in weights:
        total=combine(total,weight)
    return total


with localcontext() as ctx:
    ctx.prec=400
    a.ZERO=neg
    a.combine=combine
    a.add_to=add
    a.sumlogs=fold
    b.update(Z=neg,add=add,sumlogs=fold)
    high=D.from_float(float.fromhex("0x1.fffffffffffffp+1023"))
    strong=((-high,high),)*3
    leading=[route(strong,(1,),[1])[1]["leading"] for route in
             (a.blank_first_hit,b["first_hit_suffix"])]
    pair_input=((high,-high),(D(0),D(0)),(D(0),D(0)),(D(0),D(0)))
    pair=[route(pair_input,(1,),[(0,0,1,0,0,1)])[0][3] for route in
          (a.onset_tables,b["paired_prefix_suffix"])]
    duration=[route(strong,(1,))[0][2] for route in
              (a.duration_intervals,b["duration_live"])]
    for key,values,offset in (("gen-04",leading,D(0)),("gen-06",pair,(D(2)/D(3)).ln()),
                              ("feature-05",duration,D(2).ln())):
        corrections=[x+2*high for x in values]
        errors=[abs(x-offset) for x in corrections]
        assert max(errors)<D("1e-80"),(key,corrections,errors)
        print(json.dumps(dict(case=key,observed=list(map(str,corrections)),expected=str(offset),max_error=str(max(errors)))))
