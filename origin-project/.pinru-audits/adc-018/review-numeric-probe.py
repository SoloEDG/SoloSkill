import json,math,statistics,time
from pathlib import Path
from reference import debias,fixture,evaluate,distances,solve
out={}
r=fixture(24,20)
for name,fn in [('feature-05',lambda:debias(r)),('feature-04',lambda:(lambda row,p:[[(sum(p[i][j]*row['y'][j][d] for j in range(len(row['b'])))/row['a'][i]) for d in range(2)] for i in range(len(row['a']))])(fixture(128,96),evaluate(fixture(128,96))['plan']))]:
 values=[]
 for _ in range(3):
  start=time.perf_counter_ns();result=fn();values.append(time.perf_counter_ns()-start)
 out[name]={'times_ns':values,'median_ns':statistics.median(values),'result':result if name=='feature-05' else '128x2 barycenters'}
same=dict(r,y=r['x'],b=r['a'])
out['debiased_identity']=debias(same)
h=1e-5
# Differentiate the complete debiased criterion with respect to the existing scale.
def cost(theta):
 xx=dict(r,y=r['x'],b=r['a']); yy=dict(r,x=r['y'],a=r['b'])
 return evaluate(r,theta)['value']-(evaluate(xx,theta)['value']+evaluate(yy,theta)['value'])/2
out['debiased_gradient_error']=abs(debias(r)['gradient']-(cost(h)-cost(-h))/(2*h))
Path(__file__).with_name('review-numeric-probe.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
