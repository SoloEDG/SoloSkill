"""Measure audit decoders and their downstream training boundary in fresh processes."""
import argparse
import io
import json
from pathlib import Path
import resource
import runpy
import time

from alignlab.data import Sample, encode_samples, read_samples
from alignlab.train import Model, step

here = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument("domain",choices=["runs","clock"])
p.add_argument("route")
args = p.parse_args()
module = runpy.run_path(here/f"parser-{args.domain}.py")
stamp = time.perf_counter()
if args.domain == "runs":
    runs = ((1,(0.375,1.0)),(96000,(1.0,-0.125)),(2,(0.75,0.25)))
    options = Model(module["PARAMS"], ((0.,)*3,)*3)
    if args.route == "expanded":
        sample = Sample("样本",tuple(row for n,row in runs for _ in range(n)),module["LABELS"])
        stream = encode_samples([sample])
        data = list(read_samples(io.BytesIO(stream),max_record=len(stream)))
        model, report = step(options,data)
        result = [report["loss"], [v for row in model.velocity for v in row]]
    else:
        stream = module["packet"](runs)
        (identity, packed), = module["parse"](stream[i:i+4096] for i in range(0,len(stream),4096))
        assert identity == "样本"
        logp, gradients = module[args.route](packed)
        result = [-logp, [-x for x in gradients]]
else:
    times = list(range(9,2410,20))
    durations = [b-a for a,b in zip([0,*times],[*times,2420])]
    gaps = [(max(1,g-3),g+3) for g in durations]
    case = (32,0,2420,32,[x%32 for x in times],gaps,[2-i%5 for i in range(len(times))])
    stream = module["wire"](case)
    parsed, = module["parse"](stream[i:i+4096] for i in range(0,len(stream),4096))
    decoded = module[args.route](parsed)
    materialized = Sample("clock",tuple((v,) for _,v in decoded),(1,1,2),0.5)
    model, report = step(Model.initialize(1,3,17),[materialized])
    result = [report["loss"], model.velocity, len(decoded)]
print(json.dumps(dict(domain=args.domain, route=args.route, bytes=len(stream),
                      seconds=time.perf_counter()-stamp,
                      rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                      result=result)))
