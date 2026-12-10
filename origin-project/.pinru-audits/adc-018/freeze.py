from pathlib import Path
import hashlib
import json
import tarfile
audit=Path(__file__).resolve().parent
root=audit.parents[1]/'adc-018'
files={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
       for p in sorted(root.rglob('*')) if p.is_file() and 'build' not in p.parts and '__pycache__' not in p.parts}
snapshot=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()
(audit/'manifest.json').write_text(json.dumps({'snapshotSha256':snapshot,'files':files},indent=2))
with tarfile.open(audit/'baseline.tar.gz','w:gz') as f:
 for name in files:f.add(root/name,arcname=name)
print(snapshot)
