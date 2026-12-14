"""Finite target factorization; no temperature-dependent value is cached."""
from dataclasses import dataclass
import math,hashlib
@dataclass(frozen=True)
class Energy:
    state:int
    log_prior:float
    log_like:float
    model_id:str
    def mass(self,beta):
        return self.log_prior+(0.0 if beta==0 else beta*self.log_like)
@dataclass(frozen=True)
class Model:
    prior:tuple=(1,3,2,1,2,1,2,1)
    base:tuple=(5,2,1,2,4,2,1,2)
    def __post_init__(self):
        object.__setattr__(self,'prior',tuple(self.prior));object.__setattr__(self,'base',tuple(self.base))
        if len(self.prior)<2 or len(self.prior)!=len(self.base) or not all(math.isfinite(x) and x>=0 for x in self.prior+self.base):raise ValueError('model weights')
        if not any(p and b for p,b in zip(self.prior,self.base)):raise ValueError('empty target')
    @property
    def identity(self):return hashlib.sha256(repr((self.prior,self.base)).encode()).hexdigest()
    def weights(self,beta):
        logs=[self.energy(x).mass(beta) for x in range(len(self.base))];maximum=max(logs)
        w=[math.exp(z-maximum) for z in logs];s=math.fsum(w);return tuple(x/s for x in w)
    def energy(self,x):
        if not 0<=x<len(self.base):raise ValueError('state range')
        p,b=self.prior[x],self.base[x]
        return Energy(x,math.log(p) if p else -math.inf,4*math.log(b) if b else -math.inf,self.identity)
class Cache:
    def __init__(self,model):self.model=model;self.values={};self.misses=0
    def get(self,x):
        if x not in self.values:self.values[x]=self.model.energy(x);self.misses+=1
        return self.values[x]
