"""Immutable after-exchange observations and elementary finite-state summaries."""
from dataclasses import dataclass
import math
@dataclass(frozen=True)
class Sample:
    step:int
    slot:int
    replica:int
    state:int
    beta:float
    model_id:str
class Collector:
    def __init__(self):self.samples=[]
    def observe(self,step,replicas,betas,production):
        if not production:return
        for slot,(r,b) in enumerate(zip(replicas,betas)):
            if b==1.0:self.samples.append(Sample(step,slot,r.identity,r.energy.state,b,r.energy.model_id))
    def summary(self,nstates):
        n=len(self.samples)
        if not n:return {'count':0,'probabilities':None,'stderr':None,'iid_stderr':None}
        counts=[0]*nstates
        for s in self.samples:counts[s.state]+=1
        p=[c/n for c in counts]
        return {'count':n,'probabilities':p,'stderr':None,'iid_stderr':[math.sqrt(x*(1-x)/n) for x in p], 'uncertainty':'iid_stderr ignores time dependence; use Sampler.cycle_frequency for stationary complete cycles'}
