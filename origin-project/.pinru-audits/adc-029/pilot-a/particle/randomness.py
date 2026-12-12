import numpy as np

class Randomness:
    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        self.diagnostic_rng = np.random.default_rng(np.random.SeedSequence([seed, 87231]))

    def resample(self, w):
        n = len(w)
        positions = (self.rng.random() + np.arange(n))/n
        cdf = np.cumsum(w)
        cdf[-1] = 1.
        return np.searchsorted(cdf, positions, side='right')

    def draw(self, w, count):
        return self.diagnostic_rng.choice(len(w),size=count,p=w)
