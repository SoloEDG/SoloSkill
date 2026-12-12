import numpy as np

class Randomness:
    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)

    def resample(self, w):
        n = len(w)
        positions = (self.rng.random() + np.arange(n))/n
        cdf = np.cumsum(w)
        cdf[-1] = 1.
        return np.searchsorted(cdf, positions, side='right')

    def draw(self, w, count):
        return self.rng.choice(len(w),size=count,p=w)
