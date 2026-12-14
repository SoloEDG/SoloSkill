from pathlib import Path
import sys,time,tracemalloc,json,statistics,platform
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from pt import Sampler
from pt.exact import joint,audit

def sample():
    s=Sampler(warmup=100);s.run(10100);return s

def exact():
    s=Sampler(warmup=0);return joint(s.model,s.betas,s.proposal,s.warmup.current())
results={}
for name,fn in [('sampling',sample),('exact64',exact)]:
    fn();times=[]
    for _ in range(5):
        t=time.perf_counter();out=fn();times.append(time.perf_counter()-t)
    tracemalloc.start();out=fn();current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    results[name]={'seconds':times,'median':statistics.median(times),'python_peak':peak,'current_with_output':current}
print(json.dumps({'environment':platform.platform(),'python':platform.python_version(),'seed':30,'protocol':'warm1,time5,independent peak; full result alive; initialization and collection included','results':results},indent=2))
