"""Extrema with overlapping published totals, measured against enumeration."""
from dataclasses import dataclass
from collections import deque
import json
import random

from witnesses import timed


@dataclass
class Arc:
    dest: int
    capacity: int
    value: int
    reverse: int


class Adjacency:
    def __init__(self, size):
        self.size = size
        self.edges = [[] for _ in range(size)]

    def edge(self, a, b, cap, value):
        forward = Arc(b,cap,value,len(self.edges[b]))
        self.edges[b].append(Arc(a,0,-value,len(self.edges[a])))
        self.edges[a].append(forward)
        return forward

    def shortest(self, src, dst):
        distances = [None]*self.size
        visited = [False]*self.size
        parents = [None]*self.size
        queue = deque([src])
        distances[src] = 0
        visited[src] = True
        while queue:
            left = queue.popleft()
            visited[left] = False
            for item in self.edges[left]:
                right = item.dest
                weight = distances[left]+item.value
                if item.capacity and (distances[right] is None or distances[right]>weight):
                    distances[right] = weight
                    parents[right] = (left,item)
                    if not visited[right]:
                        queue.append(right)
                        visited[right] = True
        return parents if parents[dst] else None

    def place(self, src, dst, slots):
        for _ in range(slots):
            path = self.shortest(src,dst)
            if path is None:
                return False
            step = dst
            while step!=src:
                last, arc = path[step]
                arc.capacity -= 1
                self.edges[step][arc.reverse].capacity += 1
                step = last
        return True


def difference(rows, labels):
    return sum(((guess-y*1000)**2-(other-y*1000)**2)
               for (_,_,guess,other,_,target),y in zip(rows,labels) if target)


def bound(rows, first, second, sign):
    left = list(first)
    right = list(second)
    source = len(left)+len(right)
    sink = source+1
    graph = Adjacency(sink+1)
    places = {}
    first,second = first.copy(),second.copy()
    for i,(p,q,x,y,outcome,target) in enumerate(rows):
        if outcome is None:
            delta = 2000*(y-x) if target else 0
            places[i] = graph.edge(left.index(p),len(left)+right.index(q),1,sign*delta)
        else:
            first[p]-=outcome
            second[q]-=outcome
    if min(*first.values(),*second.values())<0 or sum(first.values())!=sum(second.values()):
        return None
    for node,key in enumerate(left):
        graph.edge(source,node,first[key],0)
    for node,key in enumerate(right,len(left)):
        graph.edge(node,sink,second[key],0)
    if not graph.place(source,sink,sum(first.values())):
        return None
    assignment = [outcome if outcome is not None else 1-places[i].capacity
                  for i,(*_,outcome,target) in enumerate(rows)]
    for p,target in first.items():
        assert sum(value for value,row in zip(assignment,rows) if row[0]==p and row[-2] is None)==target
    for q,target in second.items():
        assert sum(value for value,row in zip(assignment,rows) if row[1]==q and row[-2] is None)==target
    return difference(rows,assignment),assignment


def compare(rows, first, second):
    return bound(rows,first,second,1),bound(rows,first,second,-1)


def main():
    rows = [(0,0,500,300,None,True),(0,1,100,500,None,False),
            (1,0,750,500,None,False),(1,1,500,875,None,False)]
    quotas = [{0:1,1:1},{0:1,1:1}]
    extremes = compare(rows,*quotas)
    assert extremes==((-240000,[1,0,0,1]),(160000,[0,1,1,0]))
    rows[0]=(*rows[0][:-2],1,True)
    point = compare(rows,*quotas)
    assert point[0]==point[1]
    contradicted = compare(rows,{0:0,1:2},quotas[1])
    assert contradicted==(None,None)
    rng = random.Random(16)
    all_rows = []
    totals = [{key:0 for key in range(12)},{key:0 for key in range(12)}]
    for i in range(400):
        p,q= rng.randrange(12),rng.randrange(12)
        y = int(rng.random()<0.35)
        totals[0][p]+=y
        totals[1][q]+=y
        all_rows.append((p,q,rng.randrange(1001),rng.randrange(1001),y if i%9==0 else None,
                         (p+q)%3==0))
    low,high = compare(all_rows,*totals)
    assert low[0]<high[0]
    print(json.dumps({"offscreen_required":extremes,"label_early":point,"contradicted":contradicted,
                      "reference_400": timed(lambda:compare(all_rows,*totals)),
                      "size":len(all_rows),"target_count":sum(r[-1] for r in all_rows),
                      "extreme_millionths":[low[0],high[0]]},indent=2))


if __name__=="__main__":
    main()
