import hashlib
import json
import math
from pathlib import Path
import random
import sys
root=Path(__file__).resolve().parents[2]/'adc-018'
sys.path.insert(0,str(root))
import masslab
manifest=json.loads(Path(__file__).with_name('manifest.json').read_text())
assert all(hashlib.sha256((root/k).read_bytes()).hexdigest()==v for k,v in manifest['files'].items())
rng=random.Random(718)
maximum=0.
for _ in range(100):
 a=rng.uniform(.2,.8);b=rng.uniform(.2,.8)
 c=[[rng.uniform(-2,2) for _ in range(2)] for _ in range(2)]
 eps=rng.uniform(.4,1.)
 lo=max(0.,a+b-1);hi=min(a,b)
 delta=c[0][0]-c[0][1]-c[1][0]+c[1][1]
 for j in range(100):
  x=(lo+hi)/2
  ratio=x*(1-a-b+x)/((a-x)*(b-x))
  if delta+eps*math.log(ratio)<0:lo=x
  else:hi=x
 x=(lo+hi)/2
 expected=[[x,a-x],[b-x,1-a-b+x]]
 actual=masslab.solve(c,[a,1-a],[b,1-b],eps,tolerance=1e-12)
 assert actual['converged']
 maximum=max(maximum,max(abs(u-v) for ur,vr in zip(actual['plan'],expected) for u,v in zip(ur,vr)))
assert maximum<2e-12
rejects=0
for cost,eps in [([[1e308]*2]*2,.3),([[1e308,-1e308],[-1e308,1e308]],.3),([[1.,2.],[2.,1.]],1e-320)]:
 try:masslab.solve(cost,[.5,.5],[.5,.5],eps)
 except ValueError:rejects+=1
assert rejects==3
print(json.dumps({'snapshotSha256':manifest['snapshotSha256'],'randomAnalytic2x2':100,'maximumPlanError':maximum,'extremeRejects':rejects}))
