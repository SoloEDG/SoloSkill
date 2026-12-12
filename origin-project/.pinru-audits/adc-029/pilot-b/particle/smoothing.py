import numpy as np

class Smoother:
    def __init__(self, genealogy, random):
        self.history, self.random = genealogy, random

    def summary(self, lag=0):
        if not self.history.frames:
            raise ValueError('empty history')
        frame, idx = self.history.ancestors(lag)
        x = frame.states[idx]
        w = self.history.frames[-1].weights
        center = float(x[0])
        delta = x-center
        offset = float(np.dot(w,delta))
        mean = center+offset
        variance = float(np.dot(w,(delta-offset)**2))
        order = np.argsort(x,kind='stable')
        median = float(x[order[min(np.searchsorted(np.cumsum(w[order]),.5),len(x)-1)]])
        return dict(time=frame.time,mean=mean,variance=variance,median=median)

    def sample(self, lag=0, count=1):
        frame, idx = self.history.ancestors(lag)
        terminal = self.random.draw(self.history.frames[-1].weights,count)
        return frame.states[idx[terminal]].copy()
