import json,time,tracemalloc
import numpy as np
from particle import Engine,Nonlinear

def once():
    e=Engine(Nonlinear(q=10,r=1),n=2000,lag=8,seed=29)
    started=time.perf_counter()
    for t in range(300):
        e.step(t,float(5+3*np.sin(.1*t)))
        e.smoother.summary(min(t,8))
    return (time.perf_counter()-started)*1000,e.history.bytes,len(e.history.frames)
if __name__=='__main__':
    once();tracemalloc.start();runs=[once() for _ in range(5)];_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    print(json.dumps({'n':2000,'t':300,'lag':8,'seed':29,'warmup':1,'repetitions':5,'timing_scope':'Engine construction excluded; transitions, observation, weights, resampling, ancestry and summary included; tracemalloc active for all measured rounds','runs_ms_history_bytes_frames':runs,'median_ms':float(np.median([r[0] for r in runs])),'tracemalloc_peak_bytes':peak},indent=2))
