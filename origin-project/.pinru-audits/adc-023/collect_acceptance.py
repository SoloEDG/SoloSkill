# coding: utf-8
import pathlib,hashlib,json,re,platform,datetime,subprocess
A=pathlib.Path(__file__).parent;P=A.parent.parent/'adc-023'
def sha(b):return hashlib.sha256(b).hexdigest()
items=json.loads((A/'prompt-items.json').read_text());counts=json.loads((A/'counts.json').read_text())
bank=pathlib.Path('/Users/cool/.codex/visualizations/2026/11/27/01a21d4b-86ba-73a0-b1c4-477d380ae305/prompt_excerpt.txt');raw=bank.read_bytes()
base=json.loads((A/'baseline-manifest.json').read_text())
assert all(sha((P/name).read_bytes())==digest for name,digest in base.items()),'frozen source modified'
snapshot=sha(json.dumps(base,sort_keys=True).encode())
rows=[json.loads(l) for l in pathlib.Path('/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt').read_text().splitlines() if l and not l.startswith('#')]
modules=[
 ('sampling','Actor.sample','private environment, action RNG, hidden and episode cursor',['environment','model','fragments']),
 ('fragments','Fragment/Transition/replay','immutable trajectory identities, row validity, target-policy replay',['model']),
 ('handoff','Samplers/worker','bounded payload channel and child lifecycle',['sampling']),
 ('targets','construct','terminal discount and corrected backward target propagation',[]),
 ('correction','weights','target/behavior probability interpretation',[]),
 ('learner','evaluate/update','fixed-target recurrent backward, immutable parameter/momentum commit',['fragments','targets','correction','model']),
 ('publication','Publisher','single coordinator monotone immutable snapshot',[])]
research=[]
for i,t in enumerate(items):
 id=t['id'];pilot=id in ('feature-01','bug-01')
 evidence={'feature-01':'logs/probes.log fragment-cut: 4.06342 vs 2.47835 first target; pilot01-result/report.md',
 'bug-01':'logs/probes.log autoreset actor0 episode1 step12 final=1 delivered=-1; pilot11-result/report.md',
 'bug-02':'logs/probes.log weights(-.1,-1000) raises OverflowError',
 'opt-02':'logs/bench.log: 512 fragments,3065 transitions,median .010365583s,peak467744B'}.get(id,'pending: baseline README limitation only, task-specific actual entry and same-semantics reference not fully established')
 field={'id':id,'category':t['category'],'platformTaskType':{'Feature迭代':'功能开发','功能优化':'功能优化','Bug修复':'Bugfix'}[t['category']],
 'promptSha256':sha(t['body'].encode()),'goal':t['body'].split('。')[0], 'status':'formatted_pending_qualification',
 'baselineEvidence':evidence,'sameSemanticsBudget':'partial resource bound demonstrated in original pilot, final revised prompt requires revalidation' if pilot else 'pending; baseline benchmark cannot be inherited by this extension',
 'simplestCompleteChallenge':'complete episode buffering then existing evaluate' if id=='feature-01' else 'preserve pre-reset successor, existing targets already handles terminated' if id=='bug-01' else 'pending task-specific challenge',
 'p5Dimensions':{k:{'level':'不足困难' if pilot else '待验证','verdict':'fail' if pilot else 'pending','evidence':'blind-pilots.md' if pilot else 'no full independent implementation evidence'} for k in ['H1','H2','H3']},
 'p6Workload':{'status':'failed_pilot_upper_bound' if pilot else 'not_executed','effectiveCalls':None,
 'executedShellReturnsReported':9 if id=='feature-01' else 10 if id=='bug-01' else None,
 'allWrapperAndExecutionUpperBound':18 if id=='feature-01' else 24 if id=='bug-01' else None,
 'rawCallIdsAvailable':False,'explanation':'original pilot trace.md retained; self-recorded command trace is not complete raw tool trace; even counting wrappers cannot reach50; final changed prompt not rerun' if pilot else 'unrun; do not use project creation/review calls'},
 'terminalProbes':{'status':'original pilot completed, revised final text not full rerun' if pilot else 'pending'},
 'objectives':{'functional':'pending full final prompt acceptance','resourcePerformance':'pending final same-semantics threshold verification','correctnessBoundary':'pilot subset verified' if pilot else 'pending'},
 'independentOutcomes':{'status':'pending final full-target evidence','functionalAndNumeric':'separately validate against specified reference','resource':'separately check time/peak/retained count with counterexample exceeding boundary'},
 'promptReadback':{'report':'readback-12.md','status':'pending collection'},
 'independentReview':{'report':'blind-pilots.md' if pilot else 'readback-12.md','status':'P5 fail on pilot; final text not solved' if pilot else 'pending'}}
 research.append(field)
(A/'research.json').write_text(json.dumps(research,ensure_ascii=False,indent=2))
accept={'schemaVersion':1,'project':{'domain':'AI Infra 与底层算法','subdirection':'分布式训练数值一致性与训练状态弹性迁移','stack':'Python3.9+ standard library, actual spawn processes','snapshotSha256':snapshot,'baselineRevision':'v1','capacityLog':str(A/'capacity.md'),'environment':platform.platform()},
 'requestedCounts':counts,'qualifiedCounts':{k:0 for k in counts},'tasks':[],'historicalTasks':[],
 'researchGoals':research,'formattedPrompt':{'path':str(P/'adc-023_提示词_1211.md'),'sha256':sha((P/'adc-023_提示词_1211.md').read_bytes()),'counts':counts,'status':'formatted_pending_qualification','unmet':['pilot P5 failed','pilot P6 upper bound below50 and raw IDs unavailable','10 slots not independently solved','same semantics budget evidence incomplete','full model semantic dedup incomplete']},
 'architecture':[{'module':m,'interface':api,'ownership':owner,'dependencies':deps,'source':str(P/'arl'/f'{m}.py'),'verification':'logs/demo.log; logs/baseline-check.log','candidateMapping':'research only; not per-task qualification'} for m,api,owner,deps in modules],
 'isolation':{'containers':['adc023-pilot01','adc023-pilot11','adc023-blind'],'network':'none','mounts':[],'image':'adc021-contrastive-clean:20261211','initialFiles':'baseline-manifest.json plus each task.md / reviewer pilot prompts','evidence':'logs/isolation.log','restriction':'no host source/audit/skills bind mount; fresh context delegated agents instructed to execute only in their own container','limitation':'agent harness itself exposes host exec capability; instruction restriction not OS denial of all host access, not strongest sandbox isolation'},
 'checks':[{'name':n,'status':'pass','log':f'logs/{l}'} for n,l in [('13 unit/integration/numeric tests and compile','baseline-check.log'),('real processes demo','demo.log'),('registered learner benchmark','bench.log'),('Linux clean baseline13 tests','linux-check.log')]],
 'projectTopicBank':{'path':'/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt','topicId':'adc-023-asynchronous-recurrent-trajectory-training','registrationEvidence':'registration.*.json','latestStatus':[r for r in rows if r['projectId']=='adc-023'][-1]['status'],'events':len(rows),'projects':len(set(r['topicId'] for r in rows))},
 'promptBank':{'path':str(bank),'beforeSha256':sha(raw),'afterSha256':sha(raw),'count':len(re.findall(rb'^\d+\.',raw,re.M)),'added':0,'status':'no append: formatted only, semantic full review and budgets incomplete','readCoverage':'all bytes parsed, model full semantic review not complete; no claim of complete novelty'},
 'review':{'author':'root','reviewer':'/root/blind','independent':True,'verdict':'pilot fail; 12 readback pending','report':'blind-pilots.md'},
 'batch':{'research':12,'formatted':12,'candidates':0,'qualified':0,'platformSubmitted':0,'submissionInstruction':'await explicit user instruction'},
 'logs':['pilot01-result/trace.md','pilot11-result/trace.md','blind-pilots.md','logs/probes.log','logs/isolation.log'],
 'capacityDecision':'No evidence of12 qualified difficult tasks; pilot failure blocks formal expansion. User explicitly requests12 formatted prompts regardless of result; do not silently change locked scope or inflate engine.'}
(A/'acceptance.json').write_text(json.dumps(accept,ensure_ascii=False,indent=2));print(snapshot,accept['batch'])
