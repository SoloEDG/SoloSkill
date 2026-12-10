import json,hashlib
from pathlib import Path
p=Path(__file__).resolve().parent
names=['gen-01','gen-03','gen-05','feature-01','feature-04','feature-05']
manifest=json.loads((p/'prompt-manifest.json').read_text());hashes={x['id']:x['bodySha256'] for x in manifest['tasks']}
previous=json.loads((p/'review-own-p6.json').read_text()) if (p/'review-own-p6.json').exists() else {'tasks':{}}
output={'baselineSha256':json.loads((p/'manifest.json').read_text())['snapshotSha256'],'independent':True,'tasks':{}}
for name in names:
 if previous['tasks'].get(name,{}).get('effectiveCalls') is not None:
  output['tasks'][name]=previous['tasks'][name]
  continue
 d=p/'p6'/name
 if not (d/'meta.json').exists():
  output['tasks'][name]={'promptBodySha256':hashes[name],'P6':'queued','effectiveCalls':None};continue
 meta=json.loads((d/'meta.json').read_text());assert meta['promptBodySha256']==hashes[name]
 events=[json.loads(l) for l in (d/'trace.jsonl').read_text().splitlines()]
 tools={}
 for e in events:
  x=e.get('item',{})
  if e['type']=='item.completed' and x.get('type') in ['command_execution','file_change','mcp_tool_call','web_search']:
   tools[x['id']]=x
 completed=meta.get('exit')==0 and any(e['type']=='turn.completed' for e in events)
 output['tasks'][name]={'promptBodySha256':hashes[name],'completed':completed,'exit':meta.get('exit'),'P6':'pending','effectiveCalls':None,'rawReturnedCount':len(tools),'toolItems':{k:{q:v.get(q) for q in ['type','command','status','exit_code']} for k,v in tools.items()},'traceSha256':hashlib.sha256((d/'trace.jsonl').read_bytes()).hexdigest() if completed else None}
(p/'review-own-p6.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
for k,v in output['tasks'].items():print(k,v.get('completed'),v.get('rawReturnedCount'))
