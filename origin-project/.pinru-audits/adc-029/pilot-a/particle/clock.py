from dataclasses import dataclass
import math

@dataclass(frozen=True)
class Observation:
    time: int
    value: object

class Clock:
    def __init__(self):
        self.last = None

    def accept(self, time, value):
        if isinstance(time, bool) or not isinstance(time, int) or time < 0:
            raise ValueError('nonnegative integer time required')
        if self.last is not None and time <= self.last:
            raise ValueError('time must increase')
        if self.last is None and time != 0:
            raise ValueError('first time must be zero')
        gap = 0 if self.last is None else time - self.last
        if value is not None and not math.isfinite(float(value)):
            raise ValueError('finite observation or None required')
        return Observation(time, value), gap
