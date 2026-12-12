import sys,json,time,statistics,resource,tracemalloc,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ipc import Decoder
from ipc.budget import storage
from ipc.stream import BudgetError
P=Path(__file__).resolve().parents[1]
NAMES=("nested","replacement","delta")
raws={name:(P/"fixtures"/(name+".arrows")).read_bytes() for name in NAMES}
def work():
    values=[];peak=0
    for _ in range(100):
        d=Decoder(credits=100);d.feed(raws["nested"]);d.finish();peak=max(peak,d.peak_payload)
        while (b:=d.poll()) is not None:values.append(b.to_pydict());d.release(b)
    return values,peak
if len(sys.argv)>1:
    tracemalloc.start();values,peak=work();current,py_peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    print(json.dumps({"payload_peak":peak,"tracemalloc_peak":py_peak,"rss_high_water_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,"batches":len(values)}));raise SystemExit
results={}
for name,raw in raws.items():
    d=Decoder(credits=100);d.feed(raw);d.finish();roots=list(d.dictionaries.current.values())
    for arrays in d._batch_arrays.values():roots.extend(arrays)
    budget=sum(len(b) for b in storage(roots).values());measure=[]
    for factor in (1,2):
        limited=Decoder(credits=100,max_payload=budget*factor)
        try:
            used=limited.feed(raw)
            if used==len(raw):limited.finish();error=None
            else:error="paused: outstanding consumers prevent stage admission"
        except BudgetError as e:used=None;error=str(e)
        measure.append({"factor":factor,"budget":budget*factor,"peak_payload":limited.peak_payload,"complete":error is None,"error":error,"consumed_return":used})
    results[name]={"reference_distinct_storage":budget,"successful_generous_budget_payload_peak":d.peak_payload,"measurements":measure}
work();times=[]
for _ in range(5):
    start=time.perf_counter();work();times.append(time.perf_counter()-start)
peaks=json.loads(subprocess.check_output([sys.executable,__file__,"peak"],text=True))
print(json.dumps({"fixtures":results,"benchmark":{"warmups":1,"rounds":5,"streams_per_round":100,"seconds":times,"median_seconds":statistics.median(times),"independent_peak_process":peaks,"native_decompression_temporary_bytes":0,"scope":"nested decode+to_pydict; results held; raw input prebuilt excluded from payload and tracemalloc; RSS is Linux process high-water including interpreter and prebuilt input"}},indent=2))
