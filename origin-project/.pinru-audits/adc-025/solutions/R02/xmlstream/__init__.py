from .lexer import Lexer
from .namespaces import Namespaces
from .structure import Structure
from .query import compile_query
from .matching import matches
from .retention import Retention
from .results import Results,Result,ResultHandle
class Engine:
    def __init__(self,queries,bindings=None,*,handles=False):
        self.handles=handles
        if not queries:raise ValueError('queries required')
        self.queries=tuple(compile_query(k,v,dict(bindings or {})) for k,v in queries.items())
        self.namespaces=Namespaces();self.structure=Structure();self.retention=Retention();self.results=Results();self.document_valid=False
        self.lexer=Lexer(self._start,self._end,self.retention.text)
    def _start(self,raw,attrs):
        self.namespaces.enter(attrs);f=self.structure.enter(raw,attrs,self.namespaces)
        qs=[q.identity for q in self.queries if matches(q,self.structure.stack)]
        if qs:self.results.candidate(f,qs)
        self.retention.start(f,attrs,self.namespaces.current,bool(qs))
    def _end(self,raw):
        f=self.structure.exit(raw);payload=self.retention.end(f)
        if payload is not None:self.results.close(f.node_id,payload)
        self.namespaces.exit()
    def feed(self,chunk):
        try:self.lexer.feed(chunk)
        except Exception:
            self._abort();raise
        return self.results.drain(self.handles)
    def finish(self):
        try:self.lexer.feed(b'',True)
        except Exception:
            self._abort();raise
        self.document_valid=True;return self.results.drain(self.handles)

    def cancel_query(self, identity):
        """Stop future matches and discard undelivered matches for this identity."""
        self.queries=tuple(q for q in self.queries if q.identity != identity)
        for node_id in self.results.cancel(identity):
            self.retention.cancel(node_id)
        return self.results.drain(self.handles)

    def _abort(self):
        self.lexer.failed=True
        self.lexer.parser=None
        self.results.abort();self.retention.abort()
        self.structure.stack.clear()
        self.namespaces._stack[:]=self.namespaces._stack[:1]

    def close(self):
        """Abandon input and pending results; delivered handles remain readable."""
        self.lexer.done=True
        self._abort()
