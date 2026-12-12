from collections import deque
from dataclasses import dataclass
import numpy as np

@dataclass
class Frame:
    time: int
    states: np.ndarray
    weights: np.ndarray
    parents: np.ndarray

class Genealogy:
    def __init__(self, lag):
        self.frames = deque(maxlen=lag+1)
        self.lag = lag

    def append(self, time, states, weights, parents):
        self.frames.append(Frame(time,states.copy(),weights.copy(),parents.copy()))

    def ancestors(self, lag):
        if not isinstance(lag,int) or lag < 0:
            raise ValueError('nonnegative lag')
        if not self.frames or lag >= len(self.frames):
            raise ValueError('history unavailable')
        idx = np.arange(len(self.frames[-1].states))
        for j in range(lag):
            idx = self.frames[-1-j].parents[idx]
        frame = self.frames[-1-lag]
        return frame, idx

    @property
    def bytes(self):
        return sum(f.states.nbytes+f.weights.nbytes+f.parents.nbytes for f in self.frames)
