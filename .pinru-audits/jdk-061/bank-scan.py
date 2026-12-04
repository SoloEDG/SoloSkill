import collections, json, math, re
from pathlib import Path
audit=Path(__file__).parent
p=audit.parents[1]/'origin-project/jdk-061/jdk-061_提示词_1204.md'
bank=[json.loads(s) for s in (audit/'logs/bank-before.ndjson').read_text().splitlines()]
def grams(line):
 cleaned=''.join(re.findall(r'\w',line.lower()))
 return set(cleaned[i:i+j] for j in [2,3] for i in range(len(cleaned)-j+1))
vectors=[grams(r['body']) for r in bank]
df=collections.Counter(g for v in vectors for g in v)
idf={g:math.log(len(bank)/(1+df[g])) for g in df}
for body in [s.split('【困难】')[1] for s in p.read_text().splitlines() if '【困难】' in s]:
 v=grams(body)
 ranked=sorted(range(len(bank)), key=lambda k:sum(idf[x] for x in v & vectors[k])/math.sqrt(len(vectors[k])),reverse=True)
 print(body[:51])
 print(' | '.join(str(bank[k]['number'])+':'+bank[k]['body'][:49] for k in ranked[:4]))
