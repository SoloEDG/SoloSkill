from dataclasses import dataclass
from collections import deque

@dataclass(frozen=True)
class Result:
    node_id:int
    query:str
    expanded_name:tuple
    xml:str
    confirmation:str='subtree_closed'

class Results:
    def __init__(self):
        self.pending=deque();self.closed={}

    def candidate(self,frame):
        # Only result metadata survives element close, not attributes or frames.
        self.pending.append((frame.node_id,frame.name))

    def close(self,node_id,xml,accepted):
        # Rejected candidates remain ordering markers, but need no payload.
        self.closed[node_id]=(xml if accepted else None,accepted)

    def drain(self):
        out=[]
        while self.pending and self.pending[0][0] in self.closed:
            node_id,name=self.pending.popleft()
            xml,accepted=self.closed.pop(node_id)
            for query in accepted:out.append(Result(node_id,query,name,xml))
        return out

    def abort(self):
        self.pending.clear();self.closed.clear()
