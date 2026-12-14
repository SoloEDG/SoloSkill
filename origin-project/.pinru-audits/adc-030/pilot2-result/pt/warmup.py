"""Only proposal mixture adapts; betas remain fixed. Slot owns adaptation."""
from dataclasses import dataclass
import math
@dataclass(frozen=True)
class Frozen:
    mixtures:tuple
    at_step:int
class Warmup:
    def __init__(self,slots,steps):
        if steps<0:raise ValueError('warmup steps')
        self.steps=steps;self.mixtures=[.25]*slots;self.observations=0;self.frozen=Frozen(tuple(self.mixtures),0) if steps==0 else None
    def observe(self,taken):
        if self.frozen:return
        if len(taken)!=len(self.mixtures):raise ValueError('adaptation shape')
        self.observations+=1;gain=.1/math.sqrt(self.observations)
        for i,a in enumerate(taken):self.mixtures[i]=min(.85,max(.05,self.mixtures[i]+gain*(int(a)-.35)))
        if self.observations==self.steps:self.frozen=Frozen(tuple(self.mixtures),self.steps)
    def current(self):return self.frozen.mixtures if self.frozen else tuple(self.mixtures)
