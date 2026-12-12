"""Small standards-layout FlatBuffer writer for genuine IPC stress inputs.
No IPC decoder or pseudo-wire format is used to generate messages.
"""
import struct
from pathlib import Path

class Builder:
    def __init__(self):self.b=bytearray(4)
    def align(self,n,extra=0):
        while (len(self.b)+extra)%n:self.b.append(0)
    def table(self,fields):
        self.align(2);v=len(self.b);n=max(fields,default=-1)+1
        self.b.extend(struct.pack("<HH",4+2*n,8*(n+1)))
        self.b.extend(b"".join(struct.pack("<H",8*(i+1) if i in fields else 0) for i in range(n)))
        self.align(8);p=len(self.b);self.b.extend(bytes(8*(n+1)));struct.pack_into("<i",self.b,p,p-v)
        for i,(fmt,value) in fields.items():
            q=p+8*(i+1)
            if fmt=="ref":struct.pack_into("<I",self.b,q,value()-q)
            else:struct.pack_into("<"+fmt,self.b,q,value)
        return p
    def vector(self,items,width=4,align=4):
        self.align(align,4);p=len(self.b);self.b.extend(struct.pack("<I",len(items)))
        if width==4:
            self.b.extend(bytes(4*len(items)))
            for i,fn in enumerate(items):
                q=p+4+4*i;struct.pack_into("<I",self.b,q,fn()-q)
        else:
            for item in items:self.b.extend(struct.pack("<qq",*item))
        return p
    def string(self,s):
        self.align(4);p=len(self.b);s=s.encode();self.b.extend(struct.pack("<I",len(s))+s+b"\0");return p
    def finish(self,p):
        struct.pack_into("<I",self.b,0,p);self.align(8);return bytes(self.b)

def message(kind,header,body=b""):
    b=Builder();p=b.table({0:("h",4),1:("B",kind),2:("ref",lambda:header(b)),3:("q",len(body))})
    meta=b.finish(p);return struct.pack("<II",0xffffffff,len(meta))+meta+body

def field(b,name,kind,children=(),dictionary=False):
    tags={"utf8":5,"list":12,"struct":13}
    fields={0:("ref",lambda:b.string(name)),1:("?",True),2:("B",tags[kind]),3:("ref",lambda:b.table({})),5:("ref",lambda:b.vector([lambda f=f:f(b) for f in children]))}
    if dictionary:
        fields[4]=("ref",lambda:b.table({0:("q",0),1:("ref",lambda:b.table({0:("i",32),1:("?",True)}))}))
    return b.table(fields)

def schema():
    label=lambda b:field(b,"label","utf8",dictionary=True)
    structfield=lambda b:field(b,"item","struct",(label,))
    nested=lambda b:field(b,"history","list",(structfield,))
    return message(1,lambda b:b.table({0:("h",0),1:("ref",lambda:b.vector([lambda:label(b),lambda:nested(b)]))}))

def record(nodes,buffers,dictionary=None,delta=False):
    body=bytearray();ranges=[]
    for data in buffers:
        while len(body)%8:body.append(0)
        ranges.append((len(body),len(data)));body.extend(data)
    while len(body)%8:body.append(0)
    def header(b):return b.table({0:("q",nodes[0][0]),1:("ref",lambda:b.vector(nodes,16,8)),2:("ref",lambda:b.vector(ranges,16,8))})
    if dictionary is None:return message(3,header,bytes(body))
    return message(2,lambda b:b.table({0:("q",dictionary),1:("ref",lambda:header(b)),2:("?",delta)}),bytes(body))

def dict_message(values,delta=False,invalid=False):
    raw=b"";offsets=[0];valid=0
    for i,v in enumerate(values):
        if v is not None:valid|=1<<i;raw+=v.encode()
        offsets.append(len(raw))
    off=struct.pack("<"+"i"*len(offsets),*offsets)
    if invalid:off=struct.pack("<ii",0,len(raw)+10)
    return record([(len(values),sum(v is None for v in values))],[bytes([valid]) if None in values else b"",off,raw],0,delta)

def batch_message(n):
    keys=[0,n//2,n-1,0];idx=struct.pack("<iiii",*keys)
    # root dictionary, list -> struct -> dictionary; null list and null scalar.
    return record([(4,1),(4,1),(3,0),(3,0)],
        [b"\x07",idx,b"\x0d",struct.pack("<iiiii",0,2,2,2,3),b"",b"",struct.pack("<iii",0,n//2,n-1)])

def expected(values):
    a,b,c=values[0],values[len(values)//2],values[-1]
    return {"label":[a,b,c,None],"history":[[{"label":a},{"label":b}],None,[],[{"label":c}]]}

def workload(count=2048):
    messages=[schema(),dict_message(["seed"])];values=["seed"];oracle=[]
    for i in range(1,count+1):
        value=None if i%127==0 else ("duplicate" if i%7==0 else "value-%04d"%i)
        messages.append(dict_message([value],True));values.append(value)
        messages.append(batch_message(len(values)));oracle.append(expected(values))
    for values in (["replacement","duplicate",None],["final","final"]):
        messages.extend([dict_message(values),batch_message(len(values))]);oracle.append(expected(values))
    messages.append(struct.pack("<II",0xffffffff,0))
    return b"".join(messages),oracle
