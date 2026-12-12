"""Small transparent full-trajectory bootstrap reference; normal project oracle."""
import json,time,tracemalloc
import numpy as np
from particle.models import Nonlinear

def summary(x,w):
    center=x[0];delta=x-center;d=float(w@delta)
    order=np.argsort(x,kind='stable');i=min(np.searchsorted(np.cumsum(w[order]),.5),len(x)-1)
    return float(center+d),float(w@((delta-d)**2)),float(x[order[i]])

def once(n=2000,steps=300,lag=8,seed=29):
    model=Nonlinear(q=10,r=1);rng=np.random.default_rng(seed)
    path=None;w=np.full(n,1/n);logz=0.;out=None
    start=time.perf_counter()
    for t in range(steps):
        if t==0:x=model.initial(rng,n);path=x[:,None].copy()
        else:
            if 1/(w@w)<.5*n:
                cdf=np.cumsum(w);cdf[-1]=1.;ids=np.searchsorted(cdf,(rng.random()+np.arange(n))/n,side='right')
                path=path[ids].copy();w=np.full(n,1/n)
            x=model.transition(rng,path[:,-1],t)
            path=np.column_stack((path,x))
        ll=model.loglik(x,float(5+3*np.sin(.1*t)));raw=np.log(w)+ll;m=max(raw);z=m+np.log(np.exp(raw-m).sum());w=np.exp(raw-z);logz+=z
        out=(summary(path[:,-1],w),summary(path[:,max(0,t-lag)],w))
    return (time.perf_counter()-start)*1000,path.nbytes,float(logz),out

if __name__=='__main__':
    once();tracemalloc.start();runs=[once() for _ in range(5)];_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    print(json.dumps({'timing_scope':'same as benchmarks.run; full trajectory representation; includes two summaries and evidence','runs':runs,'median_ms':float(np.median([r[0] for r in runs])),'tracemalloc_peak_bytes':peak},indent=2))
