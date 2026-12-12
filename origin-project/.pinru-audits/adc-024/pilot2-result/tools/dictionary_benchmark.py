"""Same genuine IPC sequence and consumer schedule for both implementations."""
import sys,struct,time,statistics,tracemalloc,json,gc
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parents[1]/"tests")]
from ipc import Decoder
from ipc.arrays import Array
from ipc.dictionary import Dictionaries,Snapshot,_List,_Struct
from ipc.flatbuffer import FormatError
from stress_support import workload

class FullCopy(Dictionaries):
    """Direct reference: rebuild complete independent utf8 Arrow buffers each delta."""
    def install(self,key,array,delta):
        if delta and key not in self.current:raise FormatError("delta without base")
        values=([self.current[key].value(i) for i in range(len(self.current[key]))] if delta else [])
        values.extend(array.value(i) for i in range(len(array)))
        encoded=[v.encode("utf8") if v is not None else b"" for v in values]
        ends=[0]
        for v in encoded:ends.append(ends[-1]+len(v))
        data=b"".join(encoded);offsets=struct.pack("<"+"i"*len(ends),*ends)
        valid=bytearray((len(values)+7)//8)
        for i,v in enumerate(values):
            if v is not None:valid[i//8]|=1<<(i%8)
        value=Array(array.field,len(values),memoryview(bytes(valid)),(memoryview(offsets),memoryview(data)))
        self.current={**self.current,key:value};self.revisions[key]=self.revisions.get(key,0)+1

class Payload:
    """Count reachable distinct payload owners at real execution boundaries.
    Includes UTF8 content of materialized scalars and all bytes/bytearrays, excludes
    Python object/tuple overhead (separately measured by tracemalloc). Prebuilt
    input bytes are excluded, as required by the README measurement boundary.
    Frame-local temporaries are included at dictionary install publication boundaries.
    """
    def __init__(self,d,raw):self.d=d;self.raw=raw;self.peak=0;self.samples=0
    def sample(self,extras=()):
        seen={id(self.raw)};total=0
        def visit(v):
            nonlocal total
            if id(v) in seen:return
            seen.add(id(v))
            if isinstance(v,memoryview):visit(v.obj)
            elif isinstance(v,(bytes,bytearray)):total+=len(v)
            elif isinstance(v,str):total+=len(v.encode("utf8"))
            elif isinstance(v,(tuple,list)):
                for x in v:visit(x)
            elif isinstance(v,dict):
                for x in v.values():visit(x)
            elif isinstance(v,Array):
                visit(v.validity);visit(v.buffers);visit(v.children);visit(v.dictionary)
            elif isinstance(v,Snapshot):visit(v.values)
            elif isinstance(v,_List):visit(v.values)
            elif isinstance(v,_Struct):
                for k,x in v.items:visit(x)
            elif hasattr(v,"columns"):visit(v.columns)
        visit(self.d.dictionaries.current);visit(self.d.active)
        visit(self.d.framer.pending);visit(self.d.framer.meta);visit(extras)
        self.peak=max(self.peak,total);self.samples+=1
    def trace(self,frame,event,arg):
        name=frame.f_code.co_name;file=frame.f_code.co_filename
        selected=False
        if name=="install" and (file.endswith("dictionary.py") or file==__file__):
            import linecache
            line=linecache.getline(file,frame.f_lineno).strip()
            selected=line.startswith(("self.current=","value=Array(","value=Snapshot("))
        if selected and event in ("line","return"):
            extras=[];f=frame
            while f is not None:
                if "/ipc/" in f.f_code.co_filename or (f.f_code.co_filename==__file__ and f.f_code.co_name=="install"):
                    extras.extend(v for k,v in f.f_locals.items() if k not in ("self","fields","f","t","header","record"))
                f=f.f_back
            self.sample(extras)
        return self.trace

def run(cls,raw,oracle,payload=False):
    d=Decoder(credits=40);d.dictionaries=cls();held=[];index=0;offset=0
    meter=Payload(d,raw) if payload else None
    if meter:sys.settrace(meter.trace)
    try:
        while offset<len(raw):
            used=d.feed(memoryview(raw)[offset:]);offset+=used
            while (batch:=d.poll()) is not None:
                out=batch.to_pydict()
                if out!=oracle[index]:raise AssertionError(index)
                if (index+1)%64==0:held.append((batch,index))
                else:d.release(batch)
                index+=1
            if meter:meter.sample()
            if not used and offset<len(raw):raise AssertionError("stalled")
        d.finish()
        for batch,i in held:
            if batch.to_pydict()!=oracle[i]:raise AssertionError(i)
        for batch,i in held:d.release(batch)
        if meter:meter.sample()
    finally:
        if meter:sys.settrace(None)
    assert index==len(oracle)
    return None if meter is None else {"peak_bytes":meter.peak,"samples":meter.samples}

def main():
    raw,oracle=workload();result={"input_bytes":len(raw),"record_batches":len(oracle),"continuous_single_value_deltas":2048,"retained_every":64,"retained_peak":32}
    for name,cls in (("snapshot",Dictionaries),("full_copy",FullCopy)):
        run(cls,raw,oracle);times=[]
        for _ in range(5):
            gc.collect();start=time.perf_counter();run(cls,raw,oracle);times.append(time.perf_counter()-start)
        gc.collect();tracemalloc.start();run(cls,raw,oracle);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        print(name,"timing complete",times,"Python peak",peak,flush=True)
        payload=run(cls,raw,oracle,True)
        result[name]={"seconds":times,"median_seconds":statistics.median(times),"python_peak_bytes":peak,"payload_sampled":payload}
        print(name,json.dumps(result[name]),flush=True)
    result["timing_pass"]=result["snapshot"]["median_seconds"]<=result["full_copy"]["median_seconds"]
    result["payload_sampled_pass"]=result["snapshot"]["payload_sampled"]["peak_bytes"]<=result["full_copy"]["payload_sampled"]["peak_bytes"]
    Path("dictionary-measurements.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2),flush=True)
if __name__=="__main__":main()
