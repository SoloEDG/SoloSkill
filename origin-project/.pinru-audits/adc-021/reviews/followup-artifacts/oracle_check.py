import os,sys,json,importlib.util
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):os.environ[k]='1'
sys.path.insert(0,'/work/submitted-R02')
from contrastive.engine import Trainer
from contrastive.state import State
from contrastive.pairs import synthetic
from dataclasses import replace
import numpy as np
spec=importlib.util.spec_from_file_location('frozen_v1','/work/contrastive/__init__.py',submodule_search_locations=['/work/contrastive'])
pkg=importlib.util.module_from_spec(spec);sys.modules['frozen_v1']=pkg;spec.loader.exec_module(pkg)
from frozen_v1.engine import reference

def errors(g,r,e,er):
 out={name:max(float(np.max(np.abs(getattr(g,name)[k]-getattr(e,name)[k]))) for k in e.params) for name in ('params','m','v')}
 out['gradients']=max(float(np.max(abs(r['gradients'][k]-er['gradients'][k]))) for k in e.params)
 for k in ('loss','scale_gradient'):out[k]=abs(r[k]-er[k])
 for k in ('log_scale','scale_m','scale_v','step'):out[k]=abs(getattr(g,k)-getattr(e,k))
 return out
if __name__=='__main__':
 results=[];data=synthetic(1024,8,6,seed=122)
 for seed in (122,21):
  for case in ('random','zero_left','zero_right','saturated'):
   s=State.fresh(8,6,1024,16,seed=seed);d=data
   if case=='zero_left':d=[replace(p,left=(0.,)*8) for p in data]
   if case=='zero_right':d=[replace(p,right=(0.,)*6) for p in data]
   if case=='saturated':s=replace(s,params={k:v*40 if k.endswith('w1') else v.copy() for k,v in s.params.items()})
   for counts in ([1,0,1023],[341,342,341]):
    a=b=s;steps=[]
    with Trainer(3) as tr:
     for step in range(3):
      a,ar=reference(a,d);b,br=tr.step(b,d,counts);steps.append(errors(b,br,a,ar))
    row=dict(seed=seed,case=case,counts=counts,steps=steps);results.append(row)
    print(json.dumps(row),flush=True)
