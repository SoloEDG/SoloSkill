from pathlib import Path
import json,subprocess,sys,hashlib
p=Path(__file__).resolve().parent
codes={
'gen-05':'''import json
from masslab import solve_supported
p=solve_supported([[0.,0.],[0.,0.]],[.5,.5],[.5,.5],[(0,0),(0,1),(1,1)])
assert p['converged'] and p['plan'][0][1]==0
q=solve_supported([[0.]*3 for _ in range(3)],[.4,.4,.2],[.6,.2,.2],[(0,0),(1,0),(2,1),(2,2)])
assert q['status']=='infeasible'
print(json.dumps({'triangularPlan':p['plan'],'infeasibilityWitness':q['witness']}))''',
'feature-01':'''import json,math
from masslab import solve
p=solve([[0.,0.],[0.,0.]],[.5,.5],[.5,.5],.3,matched_mass=.7)
assert p['converged'] and max(abs(v-.175) for row in p['plan'] for v in row)<1e-8
z=solve([[0.,0.],[0.,0.]],[.5,.5],[.5,.5],.3,matched_mass=0.)
assert z['converged'] and z['value']==0
try:solve([[0.]],[.5],[.5],.3,matched_mass=.6)
except ValueError:pass
else:raise AssertionError('over capacity accepted')
print(json.dumps({'uniformPartial':p['plan'],'zeroValue':z['value']}))'''
}
for name,code in codes.items():
 d=p/'p6'/name;meta=json.loads((d/'meta.json').read_text());w=meta['workspace']
 r=subprocess.run([sys.executable,'-c',code],cwd=w,text=True,capture_output=True)
 (p/('review-'+name+'-functional.log')).write_text(r.stdout+r.stderr);print(name,r.returncode,r.stdout,r.stderr)
 assert r.returncode==0
x=json.loads((p/'review-own-p6.json').read_text())
for name in codes:
 d=p/'p6'/name;meta=json.loads((d/'meta.json').read_text());events=[json.loads(l) for l in (d/'trace.jsonl').read_text().splitlines()];tools={e['item']['id']:e['item'] for e in events if e['type']=='item.completed' and e.get('item',{}).get('type') in ['command_execution','file_change','web_search','mcp_tool_call']}
 rejected={'item_2':'environment and skill/inventory discovery'}
 ids=[k for k in tools if k not in rejected];counts={}
 for k in ids:counts[tools[k]['type']]=counts.get(tools[k]['type'],0)+1
 x['tasks'][name]={'promptBodySha256':meta['promptBodySha256'],'completed':True,'exit':meta['exit'],'effectiveCalls':len(ids),'effectiveIds':ids,'P6':'fail','toolCounts':counts,'rejectedCalls':rejected,'rawReturnedCount':len(tools),'trace':str(d/'trace.jsonl'),'traceSha256':hashlib.sha256((d/'trace.jsonl').read_bytes()).hexdigest(),'objectiveReview':'Actual solver trace reports full baseline/feature tests and budget. Independent minimal decisive boundary re-run passed; see functional log.','functionalLog':'review-'+name+'-functional.log'}
(p/'review-own-p6.json').write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
y=json.loads((p/'review-subset-p6.json').read_text());x['tasks'].update(y['tasks']);(p/'review-p6.json').write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
