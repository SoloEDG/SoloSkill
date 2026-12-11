# coding: utf-8
import hashlib, json, sys
from pathlib import Path

ROOT = Path('/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-022')
PROMPT = ROOT / 'adc-022_提示词_1211.md'
EXCLUDE_DIRS = {'__pycache__', '.git'}
FILES = []
for p in sorted(ROOT.rglob('*')):
    if not p.is_file() or p.name.endswith('.pyc') or p == PROMPT:
        continue
    if any(part in EXCLUDE_DIRS for part in p.relative_to(ROOT).parts):
        continue
    FILES.append(p)
rows = []
h = hashlib.sha256()
for p in FILES:
    rel = str(p.relative_to(ROOT))
    if rel.startswith('adc-022_提示词_'):
        continue
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    rows.append({'path': rel, 'bytes': p.stat().st_size, 'sha256': digest})
    h.update(rel.encode() + b'\0' + digest.encode() + b'\n')
out = {
    'root': str(ROOT),
    'snapshotSha256': h.hexdigest(),
    'fileCount': len(rows),
    'files': rows,
    'promptSha256': hashlib.sha256(PROMPT.read_bytes()).hexdigest() if PROMPT.exists() else None,
}
Path(__file__).with_name('snapshot.json').write_text(json.dumps(out, ensure_ascii=False, indent=2))
print(json.dumps({k: out[k] for k in ('snapshotSha256', 'fileCount', 'promptSha256')}, indent=2))
