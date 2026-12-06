import json,re,math
from collections import Counter
from pathlib import Path
audit=Path(__file__).parent
history=[json.loads(l) for l in (audit/'logs/bank-before.ndjson').read_text().splitlines()]
p=audit.parent.parent/'origin-project/jdk-063/jdk-063_提示词_1206.md'
new=[];category=''
for l in p.read_text().splitlines():
 if l.startswith('**'):category='gen' if '0-1' in l else 'feature'
 if m:=re.match(r'^(\d+)\. 【困难】(.*)',l):new.append({'id':category+'-'+m[1].zfill(2),'body':m[2]})
def gram(s):
 s=re.sub(r'[^\u4e00-\u9fff\w]','',s)
 return Counter(s[i:i+2] for i in range(len(s)-1))
freq=Counter()
for r in history+new:r['g']=gram(r['body']);freq.update(r['g'])
for r in history+new:
 v={k:n*math.log((len(history)+16)/(freq[k]+1)) for k,n in r['g'].items()}
 norm=math.sqrt(sum(x*x for x in v.values()))
 r['v']={k:x/norm for k,x in v.items()} if norm else {}
def top(r,other):
 return sorted([(sum(x*t['v'].get(k,0) for k,x in r['v'].items()),t.get('id',t.get('number')),t.get('line'),t['body']) for t in other if t is not r],reverse=True)[:5]
report={r['id']:{'history':top(r,history),'batch':top(r,new)} for r in new}
(audit/'neighbors.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
for k,v in report.items():print(k,[(x[1],x[3][:55]) for x in v['history'][:3]])
