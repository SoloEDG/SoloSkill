"""Fixed public entity workload: warmup1/repeat5, all-process traced peaks."""
import os
# Must precede importing NumPy, including in spawned workers.
for name in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):
    os.environ[name]='1'
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import json
import platform
import statistics
import time
import tracemalloc
import numpy as np
from benchmarks.fixtures import entity_graph
from contrastive.entities import EntityTrainer, entity_reference
from contrastive.state import State

LIMIT=25_680_464


def error(s, ref, report, expected):
    values=[abs(report['loss']-expected['loss']),abs(report['scale_gradient']-expected['scale_gradient']),
            float(np.max(np.abs(np.array(report['directional_losses'])-expected['directional_losses'])))]
    for group in ('params','m','v'):
        values.extend(float(np.max(np.abs(getattr(s,group)[k]-getattr(ref,group)[k]))) for k in s.params)
    values.extend(float(np.max(np.abs(report['gradients'][k]-expected['gradients'][k]))) for k in s.params)
    values.extend(abs(getattr(s,k)-getattr(ref,k)) for k in ('log_scale','scale_m','scale_v','step'))
    return max(values)


def measured(call):
    tracemalloc.start()
    start=time.perf_counter()
    result=call()
    elapsed=time.perf_counter()-start
    peak=tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return result,elapsed,peak


def main():
    data=entity_graph()
    s=State.fresh(8,6,32,16)
    # Explicit ownership makes all three ranks execute both towers regardless
    # of repeated records or record placement.
    owners={'left': {'image'+str(i):i%3 for i in range(512)},
            'right': {'text'+str(i):(i+1)%3 for i in range(768)}}
    rows=[]
    with EntityTrainer(3) as trainer:
        ref,rr=entity_reference(s,data)
        s,dr=trainer.step(s,data,owners=owners)
        assert error(s,ref,dr,rr)<=1e-11
        for r in range(5):
            # Input and old model already exist; tracing starts before entry.
            (new_ref,rr),rt,rp=measured(lambda:entity_reference(ref,data))
            (new_s,dr),dt,pp=measured(lambda:trainer.step(s,data,owners=owners))
            err=error(new_s,new_ref,dr,rr)
            peaks=dr['worker_traced_peak_bytes']
            assert err<=1e-11,err
            assert len(set(dr['worker_pids']))==3 and os.getpid() not in dr['worker_pids']
            assert max([pp]+peaks)<=LIMIT,(pp,peaks)
            assert new_s.step==r+2
            rows.append(dict(round=r,step=new_s.step,loss=dr['loss'],directional_losses=dr['directional_losses'],
                max_absolute_error_all_gradients_and_state=err,reference_seconds=rt,distributed_seconds=dt,
                reference_traced_peak_bytes=rp,parent_traced_peak_bytes=pp,worker_traced_peak_bytes=peaks,
                worker_pids=dr['worker_pids'],encoded_counts=[{k:len(v) for k,v in x.items()} for x in dr['encoded_ids']],
                wire_bytes_sent=dr['wire_bytes_sent']))
            s,ref=new_s,new_ref
    print(json.dumps(dict(protocol='warmup1/repeat5 consecutive Adam updates; threads1; parent entry through complete report/state; workers after input/model receive through commit and output serialization; all exchange/output buffers included',
        limit_bytes=LIMIT,seed=121,images=512,texts=768,records=len(data),hidden=32,embedding=16,world=3,
        python=sys.version,numpy=np.__version__,platform=platform.platform(),raw=rows,
        summary=dict(max_absolute_error=max(r['max_absolute_error_all_gradients_and_state'] for r in rows),
            parent_peak_bytes=max(r['parent_traced_peak_bytes'] for r in rows),
            worker_peak_bytes=max(max(r['worker_traced_peak_bytes']) for r in rows),
            reference_peak_bytes=max(r['reference_traced_peak_bytes'] for r in rows),
            distributed_seconds_median=statistics.median(r['distributed_seconds'] for r in rows),
            reference_seconds_median=statistics.median(r['reference_seconds'] for r in rows))),indent=2))

if __name__=='__main__':main()
