from dataclasses import dataclass
import math
@dataclass(frozen=True)
class Observation:
    id: str
    entry: float
    exit: float
    cause: int
    weight: float = 1.0
    revision: int = 0
    last_clear: float = None
    @staticmethod
    def parse(x, causes):
        if set(x) - {'id','entry','exit','cause','weight','revision','last_clear'}:
            raise ValueError('unsupported observation fields')
        if "last_clear" in x and x["last_clear"] is None:
            raise ValueError("last_clear must be finite")
        o = Observation(**x)
        o.validate(causes)
        return o

    def validate(self, causes=None):
        if not isinstance(self.id, str) or not self.id:
            raise ValueError('identity')
        if type(self.cause) is not int or self.cause < 0 or (causes is not None and self.cause > causes):
            raise ValueError('cause')
        if type(self.revision) is not int or self.revision < 0:
            raise ValueError('revision')
        values = (self.entry, self.exit, self.weight)
        if self.last_clear is not None:
            values += (self.last_clear,)
        if any(type(v) not in (int, float) or not math.isfinite(v) for v in values):
            raise ValueError('finite observation required')
        if not 0 <= self.entry < self.exit or self.weight <= 0:
            raise ValueError('observation bounds')
        if self.last_clear is not None and not self.entry <= self.last_clear < self.exit:
            raise ValueError('interval must satisfy entry <= last_clear < exit')

class Cohort:
    """Owns the currently published revision of each subject."""
    def __init__(self, causes):
        self.causes=causes; self._rows={}
    def publish(self, rows):
        proposed=dict(self._rows)
        for row in rows:
            o=Observation.parse(row,self.causes)
            old=proposed.get(o.id)
            if old and o.revision < old.revision: raise ValueError('stale revision')
            if old and o.revision == old.revision and old != o: raise ValueError('revision conflict')
            proposed[o.id]=o
        self._rows=proposed
    def snapshot(self):
        return tuple(self._rows[k] for k in sorted(self._rows))
