import numpy as np
from .clock import Clock
from .weights import Weights
from .randomness import Randomness
from .genealogy import Genealogy
from .smoothing import Smoother

class Engine:
    def __init__(self, model, n=1000, lag=8, seed=29, threshold=.5):
        if n < 1 or lag < 0 or not 0 <= threshold <= 1:
            raise ValueError('configuration')
        self.model,self.n,self.threshold = model,n,threshold
        self.clock,self.weights = Clock(),Weights(n)
        self.random = Randomness(seed)
        self.history = Genealogy(lag)
        self.smoother = Smoother(self.history,self.random)
        self.states = None

    def step(self,time,value):
        obs,gap = self.clock.accept(time,value)
        if self.states is None:
            states = self.model.initial(self.random.rng,self.n)
            parents = np.arange(self.n)
            reset = False
        else:
            reset = self.weights.ess < self.threshold*self.n
            parents = self.random.resample(self.weights.probabilities) if reset else np.arange(self.n)
            states = self.states[parents].copy()
            if value is not None:
                for t in range(time-gap+1,time+1):
                    states = self.model.transition(self.random.rng,states,t)
        ll = np.zeros(self.n) if obs.value is None else self.model.loglik(states,obs.value)
        self.weights.update(ll,reset)
        self.states = states
        self.history.append(time,states,self.weights.probabilities,parents)
        result = self.smoother.summary(0)
        result.update(log_evidence=self.weights.log_evidence,ess=self.weights.ess,valid=self.weights.valid)
        return result

    def snapshot(self):
        return self.history.frames[-1]
