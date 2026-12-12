class Predicates:
    """Compare parsed child string values without retaining their text.

    Each open comparison stores only the next literal offset (or -1 on
    mismatch). Expat text events include descendant text, but no comments/PI.
    """
    def __init__(self):
        self.candidates={}
        self.comparisons={}

    def start(self,frame,parent,queries):
        if parent in self.candidates:
            tests=[]
            for query,matched in self.candidates[parent]:
                step=query.steps[-1]
                if not matched and step.child==frame.name:
                    tests.append([query,0])
            if tests:self.comparisons[frame.node_id]=(parent,tests)
        if queries:
            self.candidates[frame.node_id]=[[q,q.steps[-1].child is None] for q in queries]

    def text(self,value):
        for parent,tests in self.comparisons.values():
            for test in tests:
                query,offset=test
                if offset>=0:
                    literal=query.steps[-1].value
                    test[1]=offset+len(value) if literal.startswith(value,offset) else -1

    def end(self,node_id):
        comparison=self.comparisons.pop(node_id,None)
        if comparison:
            parent,tests=comparison
            for query,offset in tests:
                if offset==len(query.steps[-1].value):
                    for state in self.candidates[parent]:
                        if state[0] is query:state[1]=True
        states=self.candidates.pop(node_id,())
        return tuple(q.identity for q,matched in states if matched)

    def abort(self):
        self.candidates.clear();self.comparisons.clear()
