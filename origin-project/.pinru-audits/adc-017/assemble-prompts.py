import hashlib,json
from pathlib import Path

audit=Path(__file__).resolve().parent
project=Path("/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-017")
chunks=[]
entries=[]
for category,prefix in [('0-1代码生成','gen'),('Feature迭代','feature')]:
    chunks.append(f'**{category}**')
    for i in range(1,7):
        ident=f'{prefix}-{i:02}'
        p=audit/"final-drafts"/(ident+".txt")
        body=p.read_text().strip()
        assert body and '\n' not in body and not body.startswith('#'),ident
        chunks.append(f'{i}. 【困难】{body}')
        fingerprint=hashlib.sha256(body.encode()).hexdigest()
        metadata=audit/('p6' if ident in {'gen-01','feature-01','feature-02'} else 'p6-final')/ident/'meta.json'
        if metadata.exists():
            assert fingerprint==json.loads(metadata.read_text())['promptBodySha256'],ident
        entries.append(dict(id=ident,category=category,source=str(p),bodySha256=fingerprint))
doc='\n\n'.join(chunks)+'\n'
(project/'adc-017_提示词_1210.md').write_text(doc)
(audit/'prompt-manifest.json').write_text(json.dumps(
    {'sha256':hashlib.sha256(doc.encode()).hexdigest(),'tasks':entries},ensure_ascii=False,indent=2)+'\n')
