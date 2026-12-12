import sys, gc, json, tracemalloc
sys.path.insert(0, '/work')
from xmlstream import Engine
import xml.etree.ElementTree as ET

def filter_results(rs):
    for r in rs:
        if r.query == 'candidate':
            node = ET.fromstring(r.xml)
            if not any(c.tag == '{urn:v}k' and ''.join(c.itertext()) == 'ok' for c in node):
                continue
        yield r

def compare(x):
    root = ET.fromstring(x)
    expected = []
    for i, n in enumerate(root.iter(), 1):
        if n.tag == 'item' and any(c.tag == '{urn:v}k' and ''.join(c.itertext()) == 'ok' for c in n):
            expected.append((i, 'candidate', n.tag))
        if n.tag == 'd': expected.append((i, 'independent', n.tag))
    for enc in ['utf-8', 'utf-16']:
        data = x.decode().encode(enc)
        variants = [[data[:i], b'', data[i:]] for i in range(len(data)+1)]
        variants.append([data[i:i+1] for i in range(len(data))])
        for chunks in variants:
            e = Engine({'candidate':'//item', 'independent':'//d'})
            got = []
            for chunk in chunks:
                got.extend((r.node_id,r.query,('{'+r.expanded_name[0]+'}' if r.expanded_name[0] else '')+r.expanded_name[1]) for r in filter_results(e.feed(chunk)))
            got.extend((r.node_id,r.query,('{'+r.expanded_name[0]+'}' if r.expanded_name[0] else '')+r.expanded_name[1]) for r in filter_results(e.finish()))
            assert got == expected, (got, expected)
    return len(expected)
x = b'<r xmlns:v="urn:v"><item><d/><v:k>o<!--comment--><?p x?><z><![CDATA[k]]></z></v:k><v:k>ok</v:k><item><d/><v:k>no</v:k></item></item><item xmlns:v="urn:other"><v:k>ok</v:k><d/></item><item><v:k>o&#107;</v:k><d/></item></r>'
print('R01 coarse-filter semantic cuts:', compare(x), 'expected results; UTF8/UTF16 every single cut and bytewise passed')
for suffix in [b'', b'</bad>', b'<bad></r>']:
    e=Engine({'candidate':'//item','independent':'//d'})
    got=list(filter_results(e.feed(b'<r xmlns:v="urn:v"><item><v:k>ok</v:k><d/></item>')))
    assert len(got)==2 and all(r.confirmation=='subtree_closed' for r in got)
    try:
        e.feed(suffix);e.finish()
    except ValueError: pass
    else:raise AssertionError('accepted bad suffix')
    assert not e.document_valid
    try:e.feed(b'</r>')
    except ValueError:pass
    else:raise AssertionError('resumed failed parser')
print('R01 late-error/truncation probes passed')

def r01_blocks():
    yield b'<r xmlns:p="urn:item" xmlns:v="urn:v" xmlns:w="urn:v">'
    for i in range(2048):
        k = '<v:k xmlns:v="urn:other">ok</v:k><w:k>o<z>k</z></w:k>' if i%3==0 else '<v:k xmlns:v="urn:other">ok</v:k><w:k>no</w:k>'
        yield ('<p:item>'+('x'*512)+'<d/>'+k+'</p:item>').encode()
    yield b'</r>'

def stream01():
    e=Engine({'candidate':'//p:item','independent':'//d'},{'p':'urn:item'})
    count=0
    for b in r01_blocks():
        for r in filter_results(e.feed(b)):
            count+=1
            del r
    count+=sum(1 for _ in filter_results(e.finish()))
    assert count==2731
    return count

def tree01():
    p=ET.XMLParser()
    for b in r01_blocks():p.feed(b)
    root=p.close();count=0
    for n in root.iter():
        if n.tag=='d' or n.tag=='{urn:item}item' and any(c.tag=='{urn:v}k' and ''.join(c.itertext())=='ok' for c in n):
            s=ET.tostring(n, encoding='utf-8');count+=1;del s
    assert count==2731
    return count

def r02_blocks():
    yield '<x>'.encode()*24
    for _ in range(64):yield 'x'.encode()*4096
    yield '</x>'.encode()*24

def stream02():
    e=Engine({str(i):'//x' for i in range(4)});count=0
    payload_bytes=0
    for b in r02_blocks():
        rs=e.feed(b)
        payload_bytes=max(payload_bytes,sum(len(s.encode()) for s in {id(r.xml):r.xml for r in rs}.values()))
        for r in rs:
            count+=1
            assert len(r.xml)>=262144
        del rs
    count+=len(e.finish());assert count==96
    return count,payload_bytes

def tree02():
    p=ET.XMLParser()
    for b in r02_blocks():p.feed(b)
    root=p.close();count=0
    for n in root.iter():
        for q in range(4):
            s=ET.tostring(n,encoding='utf-8');count+=1;del s
    assert count==96
    return count

def measure(f):
    f()
    out=[]
    for i in range(5):
        gc.collect();tracemalloc.start()
        result=f();peak=tracemalloc.get_traced_memory()[1];tracemalloc.stop()
        out.append({'peak_bytes':peak,'result':result})
    return out
print(json.dumps({f.__name__:measure(f) for f in [stream01,tree01,stream02,tree02]},indent=2))
