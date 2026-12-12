# coding: utf-8
import pathlib,sys,json
A=pathlib.Path(__file__).parent;P=A.parent.parent/'adc-024';sys.path.insert(0,str(P));import pyarrow as pa
from ipc import Decoder
from ipc.framing import Framer
from ipc.flatbuffer import Table
def check(name,raw):
 try:
  d=Decoder(credits=100);used=d.feed(raw);d.finish();out=[]
  while True:
   b=d.poll()
   if not b:break
   out.append(b.to_pydict());d.release(b)
  print(json.dumps({'goal':name,'used':used,'bytes':len(raw),'output':out}))
 except Exception as e:print(json.dumps({'goal':name,'error':type(e).__name__+': '+str(e)}))
def encode(batch,codec=None):
 s=pa.BufferOutputStream()
 with pa.ipc.new_stream(s,batch.schema,options=pa.ipc.IpcWriteOptions(compression=codec)) as w:w.write_batch(batch)
 return s.getvalue().to_pybytes()
base=pa.record_batch([pa.array([1,None,3],type=pa.int32())],names=['x'])
check('ZSTD',encode(base,'zstd'));check('UTF8View',encode(pa.record_batch([pa.array(['short','long'*16],type=pa.string_view())],names=['v'])))
raw=(P/'fixtures/nested.arrows').read_bytes();check('concatenated streams',raw+raw)
f=Framer();pos=0
while pos<len(raw):
 pos+=f.append(raw[pos:])
 if f.ready():
  m=f.advance()
  if m and Table(m[0]).scalar(1,'B')==1:break
check('restore with suffix without schema',raw[pos:])
