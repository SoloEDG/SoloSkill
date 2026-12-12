import numpy as np

class Weights:
    def __init__(self, n):
        self.log = np.full(n,-np.log(n))
        self.log_evidence = 0.
        self.valid = True

    @property
    def probabilities(self):
        return np.exp(self.log)

    @property
    def ess(self):
        return float(1/np.dot(self.probabilities,self.probabilities))

    def update(self, ll, reset):
        base = np.full(len(ll),-np.log(len(ll))) if reset else self.log
        raw = base + ll
        m = float(np.max(raw))
        if np.isneginf(m):
            raise ValueError('particle support exhausted')
        if not np.isfinite(m) or np.any(np.isnan(raw)) or np.any(np.isposinf(raw)):
            raise ValueError('invalid likelihood')
        z = m + np.log(np.exp(raw-m).sum())
        self.log = raw-z
        self.log_evidence += z
