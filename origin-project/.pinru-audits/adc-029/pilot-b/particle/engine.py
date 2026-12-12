import numpy as np
from copy import deepcopy
from .genealogy import Frame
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
        checkpoint = (self.clock.last, self.states, self.weights.log,
                      self.weights.log_evidence, self.weights.valid,
                      self.history.frames.copy(), deepcopy(self.random.rng.bit_generator.state))
        try:
            if self.clock.last is None and time != 0:
                raise ValueError('first time must be zero')
            obs,gap = self.clock.accept(time,value)
            first = 0 if self.states is None else time-gap+1
            result = None
            for t in range(first,time+1):
                result = self._advance(t, obs.value if t == time else None)
            return result
        except Exception:
            (self.clock.last, self.states, self.weights.log,
             self.weights.log_evidence, self.weights.valid,
             self.history.frames, rng_state) = checkpoint
            self.random.rng.bit_generator.state = rng_state
            raise

    def _advance(self,time,value):
        if self.states is None:
            states = self.model.initial(self.random.rng,self.n)
            parents = np.arange(self.n)
            reset = False
        else:
            reset = self.weights.ess < self.threshold*self.n
            parents = self.random.resample(self.weights.probabilities) if reset else np.arange(self.n)
            states = self.model.transition(self.random.rng,self.states[parents].copy(),time)
        ll = np.zeros(self.n) if value is None else self.model.loglik(states,value)
        self.weights.update(ll,reset)
        self.states = states
        self.history.append(time,states,self.weights.probabilities,parents)
        result = self.smoother.summary(0)
        result.update(log_evidence=self.weights.log_evidence,ess=self.weights.ess,valid=self.weights.valid)
        return result

    def snapshot(self):
        f = self.history.frames[-1]
        return Frame(f.time,f.states.copy(),f.weights.copy(),f.parents.copy())
