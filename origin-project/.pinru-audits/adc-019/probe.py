import sys,json,time,statistics,hashlib,tarfile
from pathlib import Path
a=Path(__file__).resolve().parent;r=a.parents[1]/'adc-019'
sys.path.insert(0,str(r))
from gaussian import fit,posterior,predict,Reader
rows=[dict(id=str(i),x=[(i%7)/7,(i%11)/11,1.],y=(i%13)/3,precision=2.) for i in range(128)]
clocks=[]
for _ in range(3):
 t=time.perf_counter_ns();p=fit(rows);pred=predict(p,[1.,2.,1.]);clocks.append(time.perf_counter_ns()-t)
result={'times_ns':clocks,'median_ns':statistics.median(clocks),'input':{'observations':128,'width':3},'prediction':pred,'budgetScope':'ordinary complete posterior fit and one prediction only; extensions require their own measurements'}
(a/'baseline-bench.json').write_text(json.dumps(result,indent=2))
(a/'demo.ndjson').write_text(''.join(json.dumps(row)+chr(10) for row in rows))
files={str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(r.rglob('*')) if p.is_file() and 'build' not in p.parts and '__pycache__' not in p.parts}
(a/'manifest.json').write_text(json.dumps({'snapshotSha256':hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest(),'files':files},indent=2))
with tarfile.open(a/'baseline.tar.gz','w:gz') as archive:
 for name in files:archive.add(r/name,arcname=name)
print(json.dumps(result))
