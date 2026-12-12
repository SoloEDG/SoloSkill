import json,platform,time,tracemalloc
import numpy as np
from particle import Engine, Nonlinear
from benchmarks.full_path import once as reference
from benchmarks.run import once as candidate

def compare():
    e=Engine(Nonlinear(q=10,r=1),n=2000,lag=8,seed=29)
    for t in range(300):
        e.step(t,float(5+3*np.sin(.1*t)))
        e.smoother.summary(min(t,8))
    ref=reference()
    ours=tuple(tuple(e.smoother.summary(lag)[k] for k in ('mean','variance','median')) for lag in (0,8))
    error=float(np.max(np.abs(np.asarray(ref[3])-np.asarray(ours))))
    assert error<1e-10,(ref[3],ours,error)
    return {'max_summary_error':error,'candidate':ours,'reference':ref[3],
            'evidence_comparison_excluded_existing_weights_defect':True}

report={'numpy':np.__version__,'python':platform.python_version(),'semantic_check':compare(),
        'protocol':'warmup one each; five tracemalloc rounds each, alternating same-process runs; construction excluded; OMP/OPENBLAS/MKL=1'}
candidate();reference()
c=[];r=[];peaks=[]
for i in range(5):
    tracemalloc.start()
    c.append(candidate())
    _,p=tracemalloc.get_traced_memory();tracemalloc.stop();peaks.append(['candidate',p])
    tracemalloc.start()
    r.append(reference())
    _,p=tracemalloc.get_traced_memory();tracemalloc.stop();peaks.append(['reference',p])
report.update(candidate_runs=c,reference_runs=r,tracemalloc_peaks=peaks,
              candidate_median_ms=float(np.median([a[0] for a in c])),
              reference_median_ms=float(np.median([a[0] for a in r])))
report['time_pass']=report['candidate_median_ms']<=report['reference_median_ms']
report['capacity_pass']=all(a[1]<=9*2000*24 for a in c)
print(json.dumps(report,indent=2))
