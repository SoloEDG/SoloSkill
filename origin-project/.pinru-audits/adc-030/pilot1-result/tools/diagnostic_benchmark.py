"""Full construction + scope + witnesses; same input, independent scalar oracle."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import json, platform, statistics, time, tracemalloc
from pt import Sampler
from pt.exact import diagnose
from tools.reference_diagnostic import reference_diagnose

results={}
for name,betas,phases in [("two_even",(1,.25),(0,)),("two_no_exchange",(1,.25),(1,)),
                          ("three_even",(1,.5,0),(0,)),("three_odd",(1,.5,0),(1,)),
                          ("two_cycle",(1,.25),(0,1)),("three_cycle",(1,.5,0),(0,1))]:
    results[name]={}
    for label,diagnostic in [("optimized",diagnose),("scalar_reference",reference_diagnose)]:
        def run():
            sampler=Sampler(betas=betas,warmup=0,seed=30)
            return diagnostic(sampler,phases)
        run()
        times=[]
        for _ in range(5):
            start=time.perf_counter();out=run();times.append(time.perf_counter()-start)
        tracemalloc.start();out=run();current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        results[name][label]={"seconds":times,"median":statistics.median(times),"python_peak_bytes":peak,
            "current_with_result_bytes":current,"result":out}
    opt,ref=results[name]["optimized"],results[name]["scalar_reference"]
    results[name]["budget_pass"]={"time":opt["median"]<=ref["median"],"peak":opt["python_peak_bytes"]<=ref["python_peak_bytes"]}
    print(name,results[name]["budget_pass"],flush=True)
report={"python":platform.python_version(),"numpy":__import__("numpy").__version__,"platform":platform.platform(),
    "protocol":"one warmup; five full fresh sampler initialization + complete joint construction + audit + model identity + scope + witnesses; separate tracemalloc run with returned diagnostic alive. Native BLAS/interpreter baseline excluded; tracemalloc covers tracked Python/NumPy allocations, not process RSS. Reference scalar enumerates each full phase and uses dense arithmetic only for cycle composition.","results":results}
Path("performance.json").write_text(json.dumps(report,indent=2))
