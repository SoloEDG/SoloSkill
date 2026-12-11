import sys,os,json,time,tracemalloc,statistics
from pathlib import Path
import numpy as np
sys.path.insert(0,'/work' if Path('/work/contrastive').is_dir() else str(Path(__file__).resolve().parents[2]/'adc-021'))
from contrastive.towers import encode,pullback
from contrastive.state import State,commit
from contrastive.engine import reference
from contrastive.pairs import synthetic

def graph_fixture():
 rng=np.random.default_rng(121)
 left=rng.normal(size=(512,8));right=rng.normal(size=(768,6))
 edges=[(j%512,j) for j in range(768)]+[((j*j+13)%512,(17*j+7)%768) for j in range(768)]
 return left,right,edges

def graph_reference(state,x,y,edges):
 a,ca=encode(x,state.params,'left');b,cb=encode(y,state.params,'right')
 s=(a@b.T)*np.exp(state.log_scale)
 target=np.zeros(s.shape,dtype=float)
 for i,j in set(edges):target[i,j]=1
 ds=np.zeros_like(s);loss=0.
 for scores,mask,reverse in [(s,target,False),(s.T,target.T,True)]:
  peak=scores.max(axis=1,keepdims=True);weights=np.exp(scores-peak);den=weights.sum(axis=1,keepdims=True)
  wanted=mask/mask.sum(axis=1,keepdims=True)
  loss+=float((np.log(den[:,0])+peak[:,0]-(scores*wanted).sum(axis=1)).mean())/2
  deriv=(weights/den-wanted)/(2*len(scores))
  ds+=deriv.T if reverse else deriv
 ga=ds@b*np.exp(state.log_scale);gb=ds.T@a*np.exp(state.log_scale);gs=float((ds*s).sum())
 pg=pullback(ga,ca,state.params,'left');pg.update(pullback(gb,cb,state.params,'right'))
 return commit(state,pg,gs),loss,pg

def measure(name,fn):
 fn();raw=[]
 for i in range(5):
  tracemalloc.start();t=time.perf_counter();result=fn();dt=time.perf_counter()-t;_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
  raw.append(dict(round=i,seconds=dt,traced_peak_bytes=peak))
 return dict(name=name,raw=raw,median_seconds=statistics.median(x['seconds'] for x in raw),max_traced_peak_bytes=max(x['traced_peak_bytes'] for x in raw))

if __name__=='__main__':
 s=State.fresh(8,6,32,16);x,y,e=graph_fixture()
 out=[measure('R01-graph512x768-1536edges',lambda:graph_reference(s,x,y,e))]
 # The small-batch peak is a reproducible resource envelope. The requested
 # large logical batch must keep its global candidate set, not reuse its loss.
 for n in [128,1024]:
  state=State.fresh(8,6,1024,16);data=synthetic(n,8,6,122)
  out.append(measure('R02-complete-%d'%n,lambda:reference(state,data)))
 print(json.dumps({'protocol':'threads1 warmup1 repeat5 max traced peak and median time; no process launch; every numpy allocation traced','results':out},indent=2))
