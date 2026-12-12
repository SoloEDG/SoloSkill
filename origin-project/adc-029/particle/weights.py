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
        if not np.isfinite(m):
            self.log = np.full(len(ll),-np.log(len(ll)))
            self.valid = True
            return
        z = m + np.log(np.exp(raw-m).sum())
        self.log = raw-z
        lm = float(np.max(ll))
        self.log_evidence += lm + np.log(np.exp(ll-lm).mean())
