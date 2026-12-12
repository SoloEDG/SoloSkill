"""Fixed task workload: streaming input, full-tree reference, immediate consumption."""
import gc,json,platform,statistics,sys,time,tracemalloc
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import xml.etree.ElementTree as ET
from xmlstream import Engine

N=2048
QUERIES={'ancestor':"/r[gate='yes']",'rejected':"/r[gate='no']",
         'candidate':"//n:item[n:flag='yes']",'descendant':'//leaf'}
BINDINGS={'n':'urn:n'}

def chunks(n=N):
    yield b'<r xmlns:n="urn:n">'
    for i in range(n):
        # Input n is rebound on alternating candidates; m remains the target URI.
        uri='urn:other' if i%2 else 'urn:n'
        flag='<m:flag>y<![CDATA[e]]><!--ignored--><?pi x?>s</m:flag>' if i%3==0 else '<n:flag>no</n:flag>'
        yield ('<m:item xmlns:m="urn:n" xmlns:n="%s" id="%d">%s<leaf>%d</leaf>%s</m:item>'%(uri,i,'x'*512,i,flag)).encode()
    yield b'<gate>yes</gate></r>'

def selected(root):
    # Independent whole-tree oracle; no production query compiler/matcher.
    for node_id,node in enumerate(root.iter(),1):
        if node is root:
            for q,literal in [('ancestor','yes'),('rejected','no')]:
                if any(c.tag=='gate' and ''.join(c.itertext())==literal for c in node):
                    yield node_id,q,node
        if node.tag=='{urn:n}item' and any(c.tag=='{urn:n}flag' and ''.join(c.itertext())=='yes' for c in node):
            yield node_id,'candidate',node
        if node.tag=='leaf':yield node_id,'descendant',node

def once(mode):
    gc.collect();tracemalloc.start();start=time.perf_counter();counts={q:0 for q in QUERIES}
    if mode=='stream':
        engine=Engine(QUERIES,BINDINGS)
        for block in chunks():
            for result in engine.feed(block):
                counts[result.query]+=1
                del result
        for result in engine.finish():
            counts[result.query]+=1
            del result
        assert engine.document_valid
        assert not engine.results.pending and not engine.retention.active
    else:
        root=ET.fromstring(b''.join(chunks()))
        for node_id,query,node in selected(root):
            payload=ET.tostring(node,encoding='unicode')
            counts[query]+=1
            del payload
    elapsed=time.perf_counter()-start;peak=tracemalloc.get_traced_memory()[1];tracemalloc.stop()
    assert counts=={'ancestor':1,'rejected':0,'candidate':683,'descendant':2048},counts
    return {'seconds':elapsed,'peak_bytes':peak,'counts':counts}

def main():
    raw={}
    for mode in ('stream','tree'):
        once(mode)
        raw[mode]=[once(mode) for _ in range(5)]
    passed=all(s['peak_bytes']<=t['peak_bytes'] for s,t in zip(raw['stream'],raw['tree']))
    output={'python':sys.version,'platform':platform.platform(),'candidates':N,'text_bytes_per_candidate':512,
            'protocol':'one full workload warmup, five measured rounds per mode; tracemalloc includes input generation, parsing, all retained pending results, and immediate result serialization/consumption',
            'raw':raw,'median_seconds':{k:statistics.median(r['seconds'] for r in v) for k,v in raw.items()},'peak_requirement_passed':passed}
    print(json.dumps(output,indent=2))
    assert passed,'stream peak exceeds full ElementTree plus per-result serialization'
if __name__=='__main__':main()
