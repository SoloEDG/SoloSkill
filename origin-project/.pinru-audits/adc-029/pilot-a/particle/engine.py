from copy import copy, deepcopy
from collections import deque
import numpy as np
from .clock import Clock
from .weights import Weights
from .randomness import Randomness
from .genealogy import Genealogy, Frame
from .smoothing import Smoother
from .models import Finite

class Engine:
    def __init__(self, model, n=1000, lag=8, seed=29, threshold=.5):
        if not isinstance(n,int) or not isinstance(lag,int) or n < 1 or lag < 0 or not 0 <= threshold <= 1:
            raise ValueError('configuration')
        self.model,self.n,self.threshold = model,n,threshold
        self.clock,self.weights = Clock(),Weights(n)
        self.random = Randomness(seed)
        self.history = Genealogy(lag)
        self.smoother = Smoother(self.history,self.random)
        self.states = None
        self.support = model.prior > 0 if isinstance(model,Finite) else None
        self.failed = False

    def step(self,time,value):
        obs,gap = self.clock.accept(time,value)
        if self.failed:
            raise ValueError('model zero support: no posterior to continue')
        rng_state = deepcopy(self.random.rng.bit_generator.state)
        weights = copy(self.weights)
        history = copy(self.history)
        history.frames = deque(self.history.frames,maxlen=self.history.frames.maxlen)
        states = self.states
        support = None if self.support is None else self.support.copy()
        result = None
        try:
            for t in range(0 if self.clock.last is None else self.clock.last+1,time+1):
                y = obs.value if t == time else None
                if states is None:
                    states = np.asarray(self.model.initial(self.random.rng,self.n))
                    parents = np.arange(self.n)
                    reset = False
                else:
                    reset = weights.ess < self.threshold*self.n
                    parents = self.random.resample(weights.probabilities) if reset else np.arange(self.n)
                    states = self.model.transition(self.random.rng,states[parents].copy(),t)
                    if support is not None:
                        support = np.any(self.model.matrix[support] > 0,axis=0)
                states = np.asarray(states)
                if states.shape != (self.n,) or not np.all(np.isfinite(states)):
                    raise ValueError('invalid model states')
                ll = np.zeros(self.n) if y is None else np.asarray(self.model.loglik(states,y))
                if ll.shape != (self.n,) or np.any(np.isnan(ll)) or np.any(np.isposinf(ll)):
                    raise ValueError('invalid model likelihood')
                if support is not None and y is not None:
                    support &= self.model.emission[:,y] > 0
                    if not np.any(support):
                        result = dict(time=t,mean=None,variance=None,median=None,
                                      log_evidence=-float('inf'),ess=0.,valid=False,status='model_zero_support')
                        break
                weights.update(ll,reset)
                history.append(t,states,weights.probabilities,parents)
            if result is None:
                result = Smoother(history,self.random).summary(0)
                result.update(log_evidence=weights.log_evidence,ess=weights.ess,valid=True)
        except Exception:
            self.random.rng.bit_generator.state = rng_state
            raise
        self.clock.last = time
        self.states,self.weights,self.support = states,weights,support
        self.history.frames = history.frames
        if not result['valid']:
            self.failed = True
            self.weights.log_evidence = -float('inf')
            self.weights.valid = False
        return result

    def snapshot(self):
        f = self.history.frames[-1]
        return Frame(f.time,f.states.copy(),f.weights.copy(),f.parents.copy())
