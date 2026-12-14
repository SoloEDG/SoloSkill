# coding: utf-8
from fractions import Fraction as F
import itertools,time,statistics,json,tracemalloc,pathlib
A=pathlib.Path(__file__).parent
prior=(1,3,2,1,2,1,2,1);base=(5,2,1,2,4,2,1,2);N=8

def trial():
 weights=[[F(prior[x]*base[x]**p) for x in range(N)] for p in (4,1)]
 marg=[[w/sum(ws) for w in ws] for ws in weights]
 kernels=[]
 for w in weights:
  rows=[]
  for x in range(N):
   row=[F(0) for _ in range(N)]
   for y in range(N):
    q=F(1,4*N)+(F(3,8) if (y-x)%N in (1,N-1) else 0)
    acc=min(F(1),w[y]/w[x]);row[y]+=q*acc;row[x]+=q*(1-acc)
   rows.append(row)
  kernels.append(rows)
 states=list(itertools.product(range(N),repeat=2));pi=[marg[0][x]*marg[1][y] for x,y in states];rows=[]
 for a,b in states:
  row=[F(0) for _ in states]
  for x,y in states:
   mass=kernels[0][a][x]*kernels[1][b][y]
   ratio=F(base[y]**3,base[x]**3);acc=min(F(1),ratio)
   row[y*N+x]+=mass*acc;row[x*N+y]+=mass*(1-acc)
  rows.append(row)
 stationary=max(abs(sum(pi[i]*rows[i][j] for i in range(64))-pi[j]) for j in range(64))
 flow=max(abs(pi[i]*rows[i][j]-pi[j]*rows[j][i]) for i in range(64) for j in range(64))
 return {'states':64,'stationarity_fraction':str(stationary),'max_flow_asymmetry':float(flow),'row_sum_error':float(max(abs(sum(r)-1) for r in rows))}
r=trial();times=[]
for _ in range(5):
 start=time.perf_counter();r=trial();times.append(time.perf_counter()-start)
tracemalloc.start();trial();_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
r.update(seconds=times,median_seconds=statistics.median(times),python_peak=peak,reference='independent Fraction full matrix; local+swap exact joint invariant, not necessarily reversible')
print(json.dumps(r,indent=2));(A/'spike.json').write_text(json.dumps(r,indent=2))
