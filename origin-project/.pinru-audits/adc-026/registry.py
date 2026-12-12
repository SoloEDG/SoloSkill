from pathlib import Path
import json,hashlib,sys,os
from datetime import datetime
from zoneinfo import ZoneInfo
A=Path(__file__).resolve().parent;B=Path('/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt')
fd=os.open(str(B)+'.lock',os.O_EXCL|os.O_CREAT|os.O_WRONLY,0o600)
try:
 old=B.read_bytes();rows=[json.loads(s) for s in old.decode().splitlines() if s and not s.startswith('#')];r=json.loads((A/'topic.json').read_text());own=[x for x in rows if x['topicId']==r['topicId']]
 assert all(x['topicId']==r['topicId'] for x in rows if x['projectId']==r['projectId'])
 assert [x['seq'] for x in rows]==list(range(1,len(rows)+1))
 for tid in {x['topicId'] for x in rows}:
  revisions=[x['revision'] for x in rows if x['topicId']==tid]
  assert revisions==list(range(1,len(revisions)+1))
 if sys.argv[1]=='baseline_ready' and (A/'reviews/FINAL_REVIEW.md').exists():
  reviewed=json.loads((A/'bank-concurrency-review.json').read_text())
  assert reviewed['coveredThrough']==len(rows) and reviewed['sha256']==hashlib.sha256(old).hexdigest(),'new concurrent bank event requires semantic review'
 r.update(seq=len(rows)+1,revision=len(own)+1,status=sys.argv[1],reason=sys.argv[2],updatedAt=datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(),dedup=own[0]['dedup'] if own else {'sha256':hashlib.sha256(old).hexdigest(),'coveredThrough':len(rows),'closest':['adc-019-gaussian-posterior-learning','adc-008-historical'],'conclusion':'Nonlinear residual graph, repeated relinearization and trial acceptance differ from one-shot Gaussian posterior and GEMM epilogue; all project purposes reviewed. Per-question semantic qualification remains separate.'})
 new=old+json.dumps(r,ensure_ascii=False).encode()+b'\n';(B.parent/'backups'/('adc026-before-%d.txt'%r['seq'])).write_bytes(old);tmp=Path(str(B)+'.adc026.tmp');tmp.write_bytes(new);os.replace(tmp,B);assert B.read_bytes().startswith(old)
 e={'seq':r['seq'],'revision':r['revision'],'status':r['status'],'before':hashlib.sha256(old).hexdigest(),'after':hashlib.sha256(new).hexdigest(),'events':len(rows)+1,'projects':len({x['topicId'] for x in rows}|{r['topicId']})}
 with (A/'registry-events.jsonl').open('a') as f:f.write(json.dumps(e)+'\n')
 print(json.dumps(e))
finally:os.close(fd);Path(str(B)+'.lock').unlink()
