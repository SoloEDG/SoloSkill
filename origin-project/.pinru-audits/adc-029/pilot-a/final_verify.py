import json, platform, numpy as np
from particle import Engine, Nonlinear, Gaussian
from benchmarks.full_path import once
e=Engine(Nonlinear(q=10,r=1),n=2000,lag=8,seed=29)
for t in range(300):
    r=e.step(t,float(5+3*np.sin(.1*t)));s=e.smoother.summary(min(t,8))
ref=once()
assert abs(r['log_evidence']-ref[2])<1e-10
for result,reference in zip((r,s),ref[3]):
    for key,value in zip(('mean','variance','median'),reference):
        assert abs(result[key]-value)<1e-10
class Rejecting(Gaussian):
    def __init__(self):
        super().__init__();self.reject=True
    def loglik(self,x,y):
        if self.reject and y==2:
            raise ValueError('injected model failure')
        return super().loglik(x,y)
m=Rejecting();a=Engine(m,n=100);b=Engine(Gaussian(),n=100)
a.step(0,0);b.step(0,0)
before=a.weights.log_evidence
try:a.step(3,2)
except ValueError:pass
else:raise AssertionError()
assert a.clock.last==0 and a.weights.log_evidence==before
m.reject=False
assert a.step(3,2)==b.step(3,2)
print(json.dumps({'standard_output_matches_full_path':True,'model_failure_retry_rng_time_evidence_atomic':True,'standard_log_evidence':r['log_evidence'],'python':platform.python_version(),'numpy':np.__version__,'machine':platform.machine()},indent=2))
