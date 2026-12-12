from dataclasses import dataclass
from collections import deque


@dataclass(frozen=True)
class Result:
    node_id: int
    query: str
    expanded_name: tuple
    xml: str
    confirmation: str = 'subtree_closed'


class ResultHandle:
    """A locally confirmed subtree. Each iterator owns an independent lease."""
    confirmation = 'subtree_closed'

    def __init__(self, frame, query, payload):
        self.node_id = frame.node_id
        self.query = query
        self.expanded_name = frame.name
        self._payload = payload

    def iter_bytes(self, chunk_size=16384):
        if not isinstance(chunk_size, int) or chunk_size < 1:
            raise ValueError('positive integer chunk size required')
        if self._payload is None:
            raise ValueError('released result')
        # Acquire now, rather than on the first next() of a generator.
        return self._payload.chunks(chunk_size)

    @property
    def xml(self):
        return b''.join(self.iter_bytes()).decode('utf-8')

    def release(self):
        self._payload = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.release()


class Results:
    def __init__(self):
        self.pending = deque()
        self.closed = {}
        self.remaining = {}

    def candidate(self, frame, queries):
        self.remaining[frame.node_id] = len(queries)
        for query in queries:
            self.pending.append((frame, query))

    def close(self, node_id, payload):
        if node_id in self.remaining:
            self.closed[node_id] = payload

    def drain(self, handles=False):
        out = []
        while self.pending and self.pending[0][0].node_id in self.closed:
            f, q = self.pending.popleft()
            handle = ResultHandle(f, q, self.closed[f.node_id])
            if handles:
                out.append(handle)
            else:
                out.append(Result(f.node_id, q, f.name, handle.xml))
            self.remaining[f.node_id] -= 1
            if not self.remaining[f.node_id]:
                del self.remaining[f.node_id]
                del self.closed[f.node_id]
        return out

    def cancel(self, query):
        pending = deque()
        removed = []
        for frame, identity in self.pending:
            if identity != query:
                pending.append((frame, identity))
                continue
            node_id = frame.node_id
            self.remaining[node_id] -= 1
            if not self.remaining[node_id]:
                del self.remaining[node_id]
                self.closed.pop(node_id, None)
                removed.append(node_id)
        self.pending = pending
        return removed

    def abort(self):
        self.pending.clear()
        self.closed.clear()
        self.remaining.clear()
