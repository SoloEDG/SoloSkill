import sys,tracemalloc,json,platform
sys.path.insert(0,'/work')
import numpy as np
from contrastive.engine import Trainer,reference
from contrastive.pairs import synthetic,Pair
from contrastive.state import State,commit
from contrastive.towers import encode,pullback
from contrastive.objective import anchor_loss

def traced(fn):
 tracemalloc.start()
 try:
  out=fn();peak=tracemalloc.get_traced_memory()[1]
 finally:tracemalloc.stop()
 return out,peak

def batched(s,data,k=16):
 # Interface-composition diagnostic, single process; not a task implementation.
 x=np.asarray([p.left for p in data]);y=np.asarray([p.right for p in data]);n=len(data)
 a=np.empty((n,16));b=np.empty((n,16))
 for side,raw,dest in [('left',x,a),('right',y,b)]:
  for i in range(0,n,k):
   z,c=encode(raw[i:i+k],s.params,side);dest[i:i+k]=z;del z,c
 ga=np.zeros_like(a);gb=np.zeros_like(b);loss=gs=0.
 for i in range(0,n,k):
  l,da,db,dt=anchor_loss(a,b,np.arange(i,min(i+k,n)),s.log_scale)
  ga+=da;gb+=db;loss+=l;gs+=dt;del da,db
 pg={key:np.zeros_like(v) for key,v in s.params.items()}
 for side,raw,d in [('left',x,ga),('right',y,gb)]:
  for i in range(0,n,k):
   z,c=encode(raw[i:i+k],s.params,side);g=pullback(d[i:i+k],c,s.params,side)
   for key,v in g.items():pg[key]+=v
   del z,c,g
 return commit(s,pg,gs),dict(loss=loss,gradients=pg,scale_gradient=gs)

def error(a,b):
 sa,ra=a;sb,rb=b
 return dict(loss=abs(ra['loss']-rb['loss']),gradient=max(np.max(abs(ra['gradients'][k]-rb['gradients'][k])) for k in sa.params),scale_gradient=abs(ra['scale_gradient']-rb['scale_gradient']),params=max(np.max(abs(sa.params[k]-sb.params[k])) for k in sa.params),m=max(np.max(abs(sa.m[k]-sb.m[k])) for k in sa.params),v=max(np.max(abs(sa.v[k]-sb.v[k])) for k in sa.params),scale=max(abs(sa.log_scale-sb.log_scale),abs(sa.scale_m-sb.scale_m),abs(sa.scale_v-sb.scale_v)))

if __name__=='__main__':
 print(json.dumps(dict(python=sys.version,numpy=np.__version__,platform=platform.platform())))
 small=synthetic(128,8,6,122);s=State.fresh(8,6,1024,16)
 reference(s,small)
 print('small_reference_peaks', [traced(lambda:reference(s,small))[1] for _ in range(5)],flush=True)
 data=synthetic(1024,8,6,122)
 with Trainer(3) as tr:
  for counts in [[1,0,1023],[341,342,341]]:
   tr.step(s,data,counts)
   rounds=[]
   for _ in range(5):
    (got,r),peak=traced(lambda:tr.step(s,data,counts));rounds.append(dict(parent=peak,workers=r['worker_traced_peak_bytes']))
   print('baseline',counts,json.dumps(rounds),flush=True)
 for variant in ['normal','zero_left','saturated']:
  d=data
  if variant=='zero_left':d=[Pair(p.occurrence,p.left_id,p.right_id,(0.,)*8,p.right) for p in data]
  sr=State.fresh(8,6,1024,16);sb=State.fresh(8,6,1024,16)
  if variant=='saturated':
   for st in [sr,sb]:
    st.params['left_w1']*=100;st.params['right_w1']*=100
  for step in range(3):
   ref=reference(sr,d);out,peak=traced(lambda:batched(sb,d));print('batch_probe',variant,step,peak,json.dumps(error(ref,out)),flush=True);sr=ref[0];sb=out[0]
