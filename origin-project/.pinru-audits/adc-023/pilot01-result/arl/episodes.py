"""Transactional episode collection and explicit, deterministic batch commits."""
from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass, field
from .fragments import Fragment
from .learner import TrainState, update


class EpisodeRows(Sequence):
    """Read-only concatenation: stores fragment references, never copies rows."""
    def __init__(self, fragments):
        self.fragments = tuple(fragments)
        self.starts = tuple(f.start for f in fragments)
        self.count = sum(len(f.rows) for f in fragments)

    def __len__(self):
        return self.count

    def __iter__(self):
        for fragment in self.fragments:
            yield from fragment.rows

    def __getitem__(self, index):
        if isinstance(index, slice):
            return tuple(self[i] for i in range(*index.indices(self.count)))
        if index < 0:
            index += self.count
        if not 0 <= index < self.count:
            raise IndexError(index)
        i = bisect_right(self.starts, index) - 1
        return self.fragments[i].rows[index - self.starts[i]]


@dataclass(frozen=True)
class Episode:
    actor: int
    episode: int
    version: int
    rows: EpisodeRows
    hidden: float = 0.0
    start: int = 0

    @property
    def identity(self):
        return self.actor, self.episode, 0


@dataclass
class _Pending:
    fragments: dict = field(default_factory=dict)
    committed: bool = False

    def ordered(self):
        return tuple(self.fragments[k] for k in sorted(self.fragments))

    def complete(self):
        position = 0
        ordered = self.ordered()
        for f in ordered:
            if f.start != position:
                return False
            position += len(f.rows)
        return bool(ordered and (ordered[-1].rows[-1].terminated or ordered[-1].rows[-1].truncated))


class EpisodeLearner:
    """receive is idempotent; commit publishes one update over all ready episodes.

    Callers define commit boundaries. Arrival order within a boundary is irrelevant.
    Original immutable fragments remain owned for exact duplicate detection.
    """
    def __init__(self, state=None):
        self.state = state if state is not None else TrainState()
        self._episodes = {}
        self.retained_rows = 0
        self.peak_retained_rows = 0
        self.last_committed = ()

    def receive(self, fragment):
        if not isinstance(fragment, Fragment):
            raise ValueError("expected Fragment")
        # Validate before any mutation, including the first fragment of an episode.
        if any(type(x) is not int for x in
               (fragment.actor, fragment.episode, fragment.start, fragment.version)):
            raise ValueError("integer positions and versions required")
        if fragment.version > self.state.policy.version:
            raise ValueError("future behavior version")
        key = fragment.actor, fragment.episode
        pending = self._episodes.get(key)
        if pending is not None:
            old = pending.fragments.get(fragment.start)
            if old is not None:
                if old != fragment:
                    raise ValueError("conflicting identity")
                return False
            if pending.committed:
                raise ValueError("episode already committed")
            start, end = fragment.start, fragment.start + len(fragment.rows)
            boundary = fragment.rows[-1].terminated or fragment.rows[-1].truncated
            for previous in pending.fragments.values():
                a, b = previous.start, previous.start + len(previous.rows)
                if start < b and a < end:
                    raise ValueError("overlapping fragments")
                previous_boundary = previous.rows[-1].terminated or previous.rows[-1].truncated
                if (previous_boundary and start >= b) or (boundary and a >= end):
                    raise ValueError("data after episode boundary")
                if b == start and previous.rows[-1].next_observation != fragment.rows[0].observation:
                    raise ValueError("observation gap")
                if end == a and fragment.rows[-1].next_observation != previous.rows[0].observation:
                    raise ValueError("observation gap")
        else:
            pending = _Pending()
        pending.fragments[fragment.start] = fragment
        self._episodes[key] = pending
        self.retained_rows += len(fragment.rows)
        self.peak_retained_rows = max(self.peak_retained_rows, self.retained_rows)
        return True

    def commit(self, lr=0.01, beta=0.9):
        ready = [(key, p) for key, p in sorted(self._episodes.items())
                 if not p.committed and p.complete()]
        if not ready:
            return self.state, ()
        episodes = []
        for (actor, episode), pending in ready:
            fragments = pending.ordered()
            episodes.append(Episode(actor, episode, max(f.version for f in fragments),
                                    EpisodeRows(fragments)))
        # update must succeed before marking episodes or publishing state.
        state, results = update(self.state, episodes, lr=lr, beta=beta)
        for _, pending in ready:
            pending.committed = True
        self.last_committed = tuple(key for key, _ in ready)
        self.state = state
        return state, results
