# coding: utf-8
import sys,pathlib,time,json,statistics,tracemalloc,struct
P=pathlib.Path(__file__).parents[2]/'adc-024';sys.path.insert(0,str(P));A=pathlib.Path(__file__).parent
import pyarrow as pa
from ipc.framing import Framer
from ipc.flatbuffer import Table
from ipc import Decoder
raw=(P/'fixtures/nested.arrows').read_bytes()
def ref():
 out=[]
 for _ in range(100):
  with pa.ipc.open_stream(raw) as r:
   out.extend(b.to_pydict() for b in r)
 return out
ref();times=[]
for _ in range(5):
 start=time.perf_counter();out=ref();times.append(time.perf_counter()-start)
tracemalloc.start();out=ref();_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
print(json.dumps({'reference':'pyarrow21.0.0','streams':100,'batches':len(out),'seconds':times,'median':statistics.median(times),'python_peak':peak,'arrow_pool_max':pa.default_memory_pool().max_memory(),'caveat':'Python allocation peak and Arrow memory pool are different incomplete scopes; not RSS'},indent=2))
# Mutate a real record's declared null_count to disagree with validity.
f=Framer();pos=0;messages=[]
while pos<len(raw):
 if f.ended:break
 pos+=f.append(raw[pos:])
 if f.ready():
  m=f.advance()
  if m:messages.append(m)
d=Decoder(credits=10)
for meta,body in messages:
 t=Table(meta)
 if t.scalar(1,'B')==3:
  rb=t.table(2);p=rb.vector(1,16)[0];changed=bytearray(meta);struct.pack_into('<q',changed,p+8,0)
  d.process(bytes(changed),body);b=d.poll();print('null_count0 accepted null field:',b.to_pydict()['integer']);break
 else:d.process(meta,body)
