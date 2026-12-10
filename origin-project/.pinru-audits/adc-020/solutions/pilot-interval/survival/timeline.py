from dataclasses import dataclass
from bisect import bisect_left
import math
@dataclass(frozen=True)
class IntervalExposure:
    before: tuple
    pieces: tuple

@dataclass(frozen=True)
class Grid:
    ends: tuple
    def __post_init__(self):
        object.__setattr__(self,'ends',tuple(self.ends))
        if not self.ends or any(not math.isfinite(t) or t<=0 for t in self.ends) or any(a>=b for a,b in zip(self.ends,self.ends[1:])):
            raise ValueError('strict positive finite grid')
    def duration(self, entry, exit):
        if not 0 <= entry < exit <= self.ends[-1]: raise ValueError('outside grid')
        left=0.0; result=[]
        for right in self.ends:
            result.append(max(0.0,min(exit,right)-max(entry,left))); left=right
        return tuple(result)
    def compile(self, observations):
        result = []
        for o in observations:
            o.validate()
            duration = self.duration(o.entry, o.exit)
            if o.last_clear is not None:
                before = (self.duration(o.entry, o.last_clear) if o.entry < o.last_clear
                          else (0.0,) * len(self.ends))
                pieces = tuple((b, dt) for b, dt in enumerate(self.duration(o.last_clear, o.exit)) if dt)
                duration = IntervalExposure(before, pieces)
            result.append((o, duration, bisect_left(self.ends, o.exit)))
        return tuple(result)
