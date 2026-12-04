from collections import Counter
from pathlib import Path
import json, math, re
base=Path(__file__).resolve().parent
root=base.parent.parent
old=[json.loads(line) for line in (base/'bank-before.ndjson').read_text().splitlines()]
new=[]
for number in range(58,62):
    p=f'jdk-{number:03}'
    prompt=root/'origin-project'/p/f'{p}_提示词_1204.md'
    if not prompt.exists():
        continue
    label=''
    for line in prompt.read_text().splitlines():
        if line.startswith('**'):
            label='gen' if '0-1' in line else 'feature'
        if m:=re.match(r'^(\d+)\. 【困难】(.*)',line):
            new.append({'number':p+'/'+label+'-'+m[1].zfill(2),'body':m[2]})
def grams(s):
    s=re.sub(r'[^\u4e00-\u9fff\w]','',s)
    return Counter([s[i:i+2] for i in range(len(s)-1)]+[s[i:i+3] for i in range(len(s)-2)])
freq=Counter()
for row in old+new:
    row['grams']=grams(row['body'])
    freq.update(row['grams'].keys())
def vector(g):
    return {s:(1+math.log(n))*math.log((len(old)+len(new)+1)/(count+1)) for s,n in g.items() if (count:=freq[s])>1}
for row in old+new:
    v=vector(row['grams'])
    norm=math.sqrt(sum(x*x for x in v.values()))
    row['vec']={s:x/norm for s,x in v.items()} if norm else {}
def ranked(row, candidates):
    v=row['vec']
    result=[]
    for other in candidates:
        if other is row:
            continue
        score=sum(x*other['vec'].get(key,0) for key,x in v.items())
        result.append((score, str(other['number']), other.get('line'),other['body']))
    return sorted(result,reverse=True)
with (base/'nearest.json').open('w') as f:
    json.dump({row['number']:{'historical':ranked(row,old)[:8],'batch':ranked(row,new)[:6]} for row in new},f,ensure_ascii=False,indent=2)
