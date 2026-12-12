from .lexer import Lexer
from .namespaces import Namespaces
from .structure import Structure
from .query import compile_query
from .matching import matches
from .retention import Retention
from .results import Results,Result
from .predicates import Predicates
class Engine:
    def __init__(self,queries,bindings=None):
        if not queries:raise ValueError('queries required')
        self.queries=tuple(compile_query(k,v,dict(bindings or {})) for k,v in queries.items())
        self.namespaces=Namespaces();self.structure=Structure();self.retention=Retention();self.results=Results();self.document_valid=False;self.predicates=Predicates()
        self.lexer=Lexer(self._start,self._end,self._text)
    def _start(self,raw,attrs):
        self.namespaces.enter(attrs);f=self.structure.enter(raw,attrs,self.namespaces)
        qs=[q for q in self.queries if matches(q,self.structure.stack)]
        parent=self.structure.stack[-2].node_id if len(self.structure.stack)>1 else None
        self.predicates.start(f,parent,qs)
        if qs:self.results.candidate(f)
        self.retention.start(f,attrs,self.namespaces.current,bool(qs))
    def _text(self,value):
        self.predicates.text(value);self.retention.text(value)
    def _end(self,raw):
        f=self.structure.exit(raw);payload=self.retention.end(f)
        accepted=self.predicates.end(f.node_id)
        if payload is not None:self.results.close(f.node_id,payload,accepted)
        self.namespaces.exit()
    def feed(self,chunk):
        try:self.lexer.feed(chunk)
        except Exception:
            self._abort();raise
        return self.results.drain()
    def finish(self):
        try:self.lexer.feed(b'',True)
        except Exception:
            self._abort();raise
        self.document_valid=True;return self.results.drain()

    def _abort(self):
        self.results.abort();self.retention.active.clear();self.retention.bytes_live=0
        self.predicates.abort();self.structure.stack.clear();self.namespaces._stack[:]=[{'xml':'http://www.w3.org/XML/1998/namespace'}]
