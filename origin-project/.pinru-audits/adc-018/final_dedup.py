import json
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path
import re
audit=Path(__file__).resolve().parent
doc=json.loads((audit/'prompt-manifest.json').read_text())
pairs=[]
for a,b in combinations(doc['tasks'],2):
    x=re.sub(r'[^\w]','',Path(a['source']).read_text())
    y=re.sub(r'[^\w]','',Path(b['source']).read_text())
    match=SequenceMatcher(None,x,y,autojunk=False).find_longest_match()
    pairs.append({'first':a['id'],'second':b['id'],'sharedCodepoints':match.size,'fragment':x[match.a:match.a+match.size]})
(audit/'final-dedup.json').write_text(json.dumps({'rootSha256':doc['sha256'],'pairs':sorted(pairs,key=lambda row:-row['sharedCodepoints'])},ensure_ascii=False,indent=2))
print(len(pairs),max(row['sharedCodepoints'] for row in pairs))
