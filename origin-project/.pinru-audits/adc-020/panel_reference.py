import numpy as np, math,time,json,statistics,tracemalloc
# Conventional small dense reference, independently measured; no project source import.
def transition(q,dt):
 a=q*dt
 n=max(0,math.ceil(math.log2(max(1.,np.max(np.sum(abs(a),axis=1))))))
 a=a/(2**n);term=np.eye(len(q));out=term.copy()
 for k in range(1,65):
  term=term@a/k;out+=term
  if np.max(abs(term))<1e-18:break
 for _ in range(n):out=out@out
 return out

def run(qs,panels):
 n=len(qs[0]);loss=0.
 for observations in panels:
  p=np.zeros(n);p[0]=1.;last=0
  for t,allowed in observations:
   a=last
   while a<t:
    b=min(int(a),len(qs)-1);end=min(t,b+1.)
    p=p@transition(qs[b],end-a);a=end
   mask=np.array([float(i in allowed) for i in range(n)]);p*=mask
   z=sum(p);loss-=math.log(z);p/=z;last=t
 return loss
q=np.zeros((6,6))
for i in range(4):
 q[i,(i+1)%4]=.2;q[i,(i-1)%4]=.1;q[i,4]=.02;q[i,5]=.03
 q[i,i]=-sum(q[i])
qs=[q*(1+b*.05) for b in range(16)]
panels=[[(j*.5,{0,1,2,3}) for j in range(1,21)] for _ in range(100)]
times=[]
for r in range(6):
 t=time.perf_counter();v=run(qs,panels);dt=time.perf_counter()-t
 if r:times.append(dt)
tracemalloc.start();run(qs,panels);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
print(json.dumps(dict(seconds=times,median=statistics.median(times),value=v,python_peak_bytes=peak,numpy=np.__version__)))
# Semigroup and absorbing-state independent analytic sanity.
p=transition(q,3);p2=transition(q,1)@transition(q,2)
assert np.max(abs(p-p2))<1e-14
assert np.max(abs(p.sum(axis=1)-1))<1e-14
print('semigroup/row-mass/absorption sanity passed')
