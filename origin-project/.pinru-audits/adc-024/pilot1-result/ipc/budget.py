"""Distinct backing allocations and explicit, revocable consumer views."""
from .arrays import Concat
import weakref

def storage(arrays):
    result={};seen=set()
    def visit(a):
        if id(a) in seen:return
        seen.add(id(a))
        if isinstance(a,Concat):
            for p in a.parts:visit(p)
            return
        for b in (a.validity,)+a.buffers:
            owner=b
            while isinstance(owner,memoryview):owner=owner.obj
            if len(owner):result[id(owner)]=owner
        for c in a.children:visit(c)
        if a.dictionary is not None:visit(a.dictionary)
    for a in arrays:visit(a)
    return result

class View:
    """Borrowed views expire with their owner; hold() makes an independent lease."""
    def __init__(self,decoder,array,token):
        self._decoder=decoder;self._array=array;self._token=token
        if len(token)==1:token.append([])
        token[1].append(weakref.ref(self))
    def _get(self):
        if not self._token[0]:raise RuntimeError("released array view")
        return self._array
    @property
    def field(self):return self._get().field
    @property
    def children(self):return tuple(View(self._decoder,c,self._token) for c in self._get().children)
    @property
    def dictionary(self):
        a=self._get().dictionary
        return View(self._decoder,a,self._token) if a is not None else None
    def __len__(self):return len(self._get())
    def value(self,i):return self._get().value(i)
    def to_pylist(self):return [self.value(i) for i in range(len(self))]
    def hold(self):return self._decoder.hold(self)
    def release(self):self._decoder.release(self)

def revoke(token):
    token[0]=False
    for ref in token[1]:
        view=ref()
        if view is not None:view._array=None
    token[1].clear()
