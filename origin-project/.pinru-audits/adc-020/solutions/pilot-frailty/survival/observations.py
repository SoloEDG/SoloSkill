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
    group: str = None
    roster: tuple = ()
    def __post_init__(self):
        object.__setattr__(self, 'roster', tuple(sorted(self.roster)))
    @staticmethod
    def parse(x, causes):
        if set(x) - {'id','entry','exit','cause','weight','revision','group','roster'}:
            raise ValueError('unsupported observation fields')
        roster = x.get('roster', ())
        if not isinstance(roster, (list, tuple)) or any(not isinstance(v, str) or not v for v in roster):
            raise ValueError('roster identities')
        o = Observation(**x)
        if o.group is not None:
            if not isinstance(o.group, str) or not o.group or not o.roster or len(set(o.roster)) != len(o.roster):
                raise ValueError('group identity or complete roster')
        elif o.roster:
            raise ValueError('roster requires group')
        if not isinstance(o.id,str) or not o.id or type(o.cause) is not int or not 0 <= o.cause <= causes:
            raise ValueError('identity or cause')
        if type(o.revision) is not int or o.revision < 0:
            raise ValueError('revision')
        if any(type(v) not in (int,float) or not math.isfinite(v) for v in (o.entry,o.exit,o.weight)):
            raise ValueError('finite observation required')
        if not 0 <= o.entry < o.exit or o.weight <= 0:
            raise ValueError('observation bounds')
        return o

class Cohort:
    """Owns the currently published revision of each subject."""
    def __init__(self, causes):
        self.causes=causes; self._rows={}
    def publish(self, rows):
        proposed=dict(self._rows)
        for row in rows:
            o=Observation.parse(row,self.causes)
            if o.group is not None: raise ValueError('use GroupCohort for grouped records')
            old=proposed.get(o.id)
            if old and o.revision < old.revision: raise ValueError('stale revision')
            if old and o.revision == old.revision and old != o: raise ValueError('revision conflict')
            proposed[o.id]=o
        self._rows=proposed
    def snapshot(self):
        return tuple(self._rows[k] for k in sorted(self._rows))
