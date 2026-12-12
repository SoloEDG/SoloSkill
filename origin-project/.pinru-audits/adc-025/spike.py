import xml.sax,io,json,tracemalloc,time
class H(xml.sax.ContentHandler):
 def __init__(self):super().__init__();self.names=[]
 def startElementNS(self,name,qname,attrs):self.names.append((name,dict(attrs)))
def run(data,chunks):
 p=xml.sax.make_parser();p.setFeature(xml.sax.handler.feature_namespaces,True);h=H();p.setContentHandler(h)
 for chunk in chunks:p.feed(chunk)
 p.close();return h.names
x=b'<r xmlns="urn:a"><x id="1"/><x xmlns="urn:b"><a:z xmlns:a="urn:a"/></x></r>'
expected=run(x,[x]);assert all(run(x,[x[:i],x[i:]])==expected for i in range(len(x)+1))
raw=[];data=b'<r>'+b'<x id="a">text</x>'*20000+b'</r>'
for i in range(5):
 tracemalloc.start();t=time.perf_counter();h=run(data,[data[j:j+4096] for j in range(0,len(data),4096)]);dt=time.perf_counter()-t;peak=tracemalloc.get_traced_memory()[1];tracemalloc.stop();raw.append(dict(seconds=dt,peak=peak))
print(json.dumps({'all_single_cuts':len(x)+1,'expanded_names':str(expected),'ordinary_sax_already_solves_namespace_and_chunking':True,'measurements_including_collected_output':raw},indent=2))
