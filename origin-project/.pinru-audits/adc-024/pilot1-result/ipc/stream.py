"""Incremental input, complete-batch atomic publication and explicit consumer credit."""
from dataclasses import dataclass
from .flatbuffer import Table,FormatError
from .framing import Framer
from .schema import parse,dictionary_types
from .dictionary import Dictionaries
from .layout import decode
from .budget import View,storage,revoke
@dataclass
class Batch:
    columns:tuple
    revisions:dict
    released:bool=False
    def to_pydict(self):
        if self.released:raise RuntimeError('released')
        return {a.field.name:a.to_pylist() for a in self.columns}
class BudgetError(FormatError):pass

class Decoder:
    def __init__(self,max_message=16*1024*1024,max_decoded=32*1024*1024,credits=2,max_payload=32*1024*1024):
        if min(max_message,max_decoded,credits,max_payload)<=0:raise ValueError('positive limits')
        self.framer=Framer(max_message);self.max_decoded=max_decoded;self.credits=credits
        self.max_payload=max_payload;self.peak_payload=0;self.leases={};self._processing=();self._batch_arrays={}
        self.fields=None;self.types={};self.dictionaries=Dictionaries();self.queue=[];self.active={};self.error=None
    def _owners(self,consumers=True):
        roots=list(self.dictionaries.current.values())
        if consumers:
            for arrays in self._batch_arrays.values():roots.extend(arrays)
            roots.extend(v._array for v in self.leases.values())
        owners=storage(roots)
        for b in (self.framer.pending,self.framer.meta)+self._processing:
            if b is not None and len(b):owners[id(b)]=b
        return owners
    @property
    def payload_bytes(self):return sum(len(b) for b in self._owners().values())
    def _sample(self):
        n=self.payload_bytes
        if n>self.max_payload:raise AssertionError("payload accounting exceeded cap")
        self.peak_payload=max(self.peak_payload,n)
    def hold(self,view):
        if not isinstance(view,View) or view._decoder is not self:raise ValueError("foreign view")
        a=view._get();v=View(self,a,[True]);self.leases[id(v)]=v;return v
    def feed(self,data):
        if self.error:raise FormatError('decoder failed: '+self.error)
        v=memoryview(data);used=0
        try:
            while used<len(v) or self.framer.ready():
                if self.framer.ended:
                    if used<len(v):raise FormatError('bytes after EOS')
                    break
                if len(self.active)>=self.credits:break
                if not self.framer.ready():
                    # Reserve the entire remaining stage before accepting any of it.
                    remaining=self.framer.want-len(self.framer.pending)
                    if self.payload_bytes+remaining>self.max_payload:
                        irreducible=sum(len(b) for b in self._owners(False).values())+remaining
                        if irreducible>self.max_payload:raise BudgetError("message and current dictionaries cannot fit payload budget")
                        break
                    used+=self.framer.append(v[used:]);self._sample()
                    if not self.framer.ready():break
                message=self.framer.advance()
                if message:
                    self._processing=message
                    self.process(*message)
                    self._processing=()
                del message
                self._sample()
            return used
        except Exception as e:
            self.error=str(e);self._processing=();raise
    def process(self,meta,body):
        t=Table(meta);kind=t.scalar(1,'B');header=t.table(2)
        if kind==1:
            if self.fields is not None or body:raise FormatError('schema order')
            fields=parse(header);types=dictionary_types(fields);self.fields=fields;self.types=types
        elif kind in (2,3):
            if self.fields is None:raise FormatError('schema missing')
            if kind==2:
                key=header.scalar(0,'q')
                if key not in self.types:raise FormatError('unknown dictionary')
                arrays=decode((self.types[key],),header.table(1),body,self.dictionaries.current,self.max_decoded)
                self.dictionaries.install(key,arrays[0],header.scalar(2,'?'))
            else:
                arrays=decode(self.fields,header,body,self.dictionaries.current,self.max_decoded)
                token=[True]
                batch=Batch(tuple(View(self,a,token) for a in arrays),dict(self.dictionaries.revisions))
                batch._token=token;self._batch_arrays[id(batch)]=arrays
                self.active[id(batch)]=batch;self.queue.append(batch)
        else:raise FormatError('unsupported message')
    def poll(self):return self.queue.pop(0) if self.queue else None
    def release(self,batch):
        if isinstance(batch,View):
            if self.leases.get(id(batch)) is not batch:raise ValueError("unknown array lease")
            del self.leases[id(batch)];revoke(batch._token);return
        if id(batch) not in self.active or self.active[id(batch)] is not batch:raise ValueError('unknown lease')
        del self.active[id(batch)];del self._batch_arrays[id(batch)];revoke(batch._token);batch.released=True;batch.columns=()
    def finish(self):
        if self.error:raise FormatError('decoder failed')
        self.framer.finish()
