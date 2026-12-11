"""Throwaway preconstruction challenge: full-matrix objective and ownership."""
import json,time,tracemalloc,platform,os,sys
import numpy as np

def dense(a,b):
 s=a@b.T/0.2
 p=np.exp(s-s.max(1,keepdims=True));p/=p.sum(1,keepdims=True)
 q=np.exp(s-s.max(0,keepdims=True));q/=q.sum(0,keepdims=True)
 n=len(a);eye=np.eye(n)
 loss=-0.5*(np.log(np.diag(p)).mean()+np.log(np.diag(q)).mean())
 d=(p+q-2*eye)/(2*n*0.2)
 return loss,d@b,d.T@a

def local(a,b,indices):
 # Separate both anchor directions, including remote-key gradients.
 n=len(a);ai=a[indices];bi=b[indices]
 s=ai@b.T/0.2;t=bi@a.T/0.2
 p=np.exp(s-s.max(1,keepdims=True));p/=p.sum(1,keepdims=True)
 q=np.exp(t-t.max(1,keepdims=True));q/=q.sum(1,keepdims=True)
 rows=np.arange(len(indices));loss=-np.log(p[rows,indices]).sum()-np.log(q[rows,indices]).sum()
 p[rows,indices]-=1;q[rows,indices]-=1
 p/=2*n*0.2;q/=2*n*0.2
 ga=q.T@bi;gb=p.T@ai;ga[indices]+=p@b;gb[indices]+=q@a
 return loss/(2*n),ga,gb

if __name__=='__main__':
 rng=np.random.default_rng(21);a=rng.normal(size=(17,7));b=rng.normal(size=(17,7))
 ref=dense(a,b);parts=[local(a,b,x) for x in [list(range(0,2)),list(range(2,17)),[]]]
 errs=[float(np.max(np.abs(sum(p[k] for p in parts)-ref[k]))) for k in range(3)]
 raw=[]
 for n in [256,1024]:
  aa=rng.normal(size=(n,16));bb=rng.normal(size=(n,16));dense(aa,bb)
  for repeat in range(5):
   tracemalloc.start();t=time.perf_counter();dense(aa,bb);dt=time.perf_counter()-t;_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
   raw.append(dict(n=n,repeat=repeat,seconds=dt,traced_peak_bytes=peak))
 print(json.dumps(dict(platform=platform.platform(),python=sys.version,numpy=np.__version__,pid=os.getpid(),uneven_and_empty_errors=errs,measurements=raw),indent=2))
