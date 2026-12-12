# coding: utf-8
import sys,pathlib,struct,tracemalloc,json
A=pathlib.Path(__file__).parent;P=A.parent.parent/'adc-024';sys.path.insert(0,str(P))
import pyarrow as pa
from ipc.framing import Framer
from ipc.flatbuffer import Table
from ipc import Decoder
batch=pa.record_batch([pa.array(['x'*(2*1024*1024)])],names=['text']);sink=pa.BufferOutputStream()
with pa.ipc.new_stream(sink,batch.schema,options=pa.ipc.IpcWriteOptions(compression='lz4')) as w:w.write_batch(batch)
raw=sink.getvalue().to_pybytes();f=Framer();offset=0;d=Decoder(max_decoded=32768)
while offset<len(raw) and not f.ended:
 offset+=f.append(raw[offset:])
 if f.ready():
  msg=f.advance()
  if not msg:continue
  meta,body=msg;t=Table(meta)
  if t.scalar(1,'B')==3:
   rb=t.table(2);ranges=[(rb.u(p,'q'),rb.u(p+8,'q')) for p in rb.vector(2,16)]
   changed=bytearray(body);off,n=ranges[-1];struct.pack_into('<q',changed,off,1)
   tracemalloc.start()
   try:d.process(meta,bytes(changed));result='unexpected success'
   except Exception as e:result=type(e).__name__+': '+str(e)
   current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
   print(json.dumps({'declared_output':1,'actual_expanded':2*1024*1024,'configured_decoded':32768,'compressed_body':len(body),'python_peak':peak,'result':result,'finding':'reject after full decompression; native transient may be larger'}));break
  d.process(meta,body)
