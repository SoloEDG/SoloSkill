# coding: utf-8
import json,hashlib
from pathlib import Path
a=Path(__file__).resolve().parent;r=a.parents[1]/'adc-019'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=json.loads((a/'manifest.json').read_text())
assert all(sha(r/name)==digest for name,digest in base['files'].items())
history=json.loads((a/'history-scan.json').read_text())
bank=Path('/Users/cool/.codex/visualizations/2026/11/27/01a21d4b-86ba-73a0-b1c4-477d380ae305/prompt_excerpt.txt')
assert sha(bank)==history['sha']
topic=Path('/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt')
prior=a/'topics-before-reserved.txt'
assert topic.read_bytes().startswith(prior.read_bytes())
rows=[json.loads(line) for line in topic.read_text().splitlines() if line and not line.startswith('#')]
revisions={}
for n,row in enumerate(rows,1):
 assert row['seq']==n and row['revision']==revisions.get(row['topicId'],0)+1
 revisions[row['topicId']]=row['revision']
goals=json.loads((a/'research-goals.json').read_text())['goals']
review_files={p.name:json.loads(p.read_text()) for p in a.glob('review*preflight.json')}
research=[{'id':tag,'goal':goal,'subdirection':direction,'status':'research_only','budget':'pending_full_semantic_reference','P5':'not_formally_reviewed','P6':'not_executed','effectiveP6':None} for tag,goal,direction in goals]
preflight=json.loads((a/'review-preflight.json').read_text())
assert preflight['baselineSha256']==base['snapshotSha256']
for goal in research:
 goal['independentPreflight']=preflight['researchGoals'].get(goal['id'],{})
 goal['status']=goal['independentPreflight'].get('researchStatus','research_only')
result={'project':{'id':'adc-019','path':str(r),'snapshotSha256':base['snapshotSha256'],'stack':['Python standard library','C++20','CPU']},
 'requestedCounts':{'0-1代码生成':6,'Feature迭代':6},'formattedCounts':{'0-1代码生成':0,'Feature迭代':0},'candidateCounts':{'0-1代码生成':0,'Feature迭代':0},'qualifiedCounts':{'0-1代码生成':0,'Feature迭代':0},
 'suiteStatus':'research_only_not_qualified','formattedPrompt':None,'tasks':[],'historicalTasks':[],'researchGoals':research,
 'checks':{'unit':{'status':'pass','tests':4,'log':'baseline.log'},'nativeSanitizers':{'status':'pass','tests':4,'log':'sanitize.log'},'cliFit':{'status':'pass','log':'cli-fit.json'}},
 'independentPreflight':review_files,'platformHistory':{'snapshotList':history['platform'],'snapshotFullDetails':history['details'],'liveStatus':'not_completed','reason':'current browser control tools unavailable; historical snapshots are not a live scan'},
 'promptBank':{'path':str(bank),'recordsBefore':history['count'],'recordsAfter':history['count'],'added':0,'shaBefore':history['sha'],'shaAfter':sha(bank)},
 'projectTopicBank':{'path':str(topic),'topicId':'adc-019-gaussian-posterior-learning','status':'baseline_ready','revision':3,'projects':len({row['topicId'] for row in rows}),'events':len(rows),'shaBefore':sha(prior),'shaAfter':sha(topic),'log':'topic-bank.log'}}
(a/'acceptance.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+chr(10))
print('baseline file hashes unchanged; prompt TXT unchanged; project lifecycle verified')
print(json.dumps(result['projectTopicBank'],ensure_ascii=False))
