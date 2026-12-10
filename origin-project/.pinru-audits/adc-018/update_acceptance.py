# coding: utf-8
"""Build the final evidence index without promoting incomplete research."""
from collections import Counter
import hashlib
import json
from pathlib import Path

audit=Path(__file__).resolve().parent
root=audit.parents[1]/'adc-018'
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=read(audit/'manifest.json')
doc=read(audit/'prompt-manifest.json')
assert all(sha(root/p)==h for p,h in base['files'].items())
assert sha(root/'adc-018_提示词_1210.md')==doc['sha256']
reports={}
for path in sorted(audit.glob('review*.json')):
    body=read(path)
    if isinstance(body,dict):
        reports[path.name]=body
assessments=[]
for task in doc['tasks']:
    tag=task['id']
    directory=audit/('p6-corrected' if tag=='gen-04' else 'p6')/tag
    meta=read(directory/'meta.json') if (directory/'meta.json').exists() else {}
    events=[]
    if (directory/'trace.jsonl').exists():
        for line in (directory/'trace.jsonl').read_text().splitlines():
            try:events.append(json.loads(line))
            except json.JSONDecodeError:pass
    completed=any(e.get('type')=='turn.completed' for e in events) and meta.get('exit')==0
    kinds={'command_execution','file_change','mcp_tool_call','web_search','dynamic_tool_call','image_view'}
    items={e['item']['id']:e['item'] for e in events if e.get('type')=='item.completed' and e.get('item',{}).get('type') in kinds}
    p5=None;p6=None
    for file,body in reports.items():
        entries=body.get('tasks',body.get('subjects',{}))
        if isinstance(entries,list):entries={t['id']:t for t in entries}
        row=entries.get(tag) if isinstance(entries,dict) else None
        if row and row.get('promptBodySha256',row.get('promptSha256'))==task['bodySha256']:
            entry=dict(row,report=file)
            if any(k in row for k in ('P5','p5','dimensions','p5Dimensions')):p5=entry
            if any(k in row for k in ('effectiveCalls','effectiveCount','effectiveReturnedCalls','validCalls')):p6=entry
    effective=next((p6[key] for key in ('effectiveCalls','effectiveCount','effectiveReturnedCalls','validCalls') if p6 and key in p6),None)
    if meta:assert meta['baselineSha256']==base['snapshotSha256'] and meta['promptBodySha256']==task['bodySha256']
    if effective is not None:
        assert completed and effective<=len(items)
        if p6.get('traceSha256'):
            assert sha(directory/'trace.jsonl')==p6['traceSha256']
        ids=p6.get('effectiveIds')
        if ids is not None:
            assert len(ids)==len(set(ids))==effective
            assert set(ids)<=set(items)
            actual=dict(Counter(items[item]['type'] for item in ids))
            counts=p6.get('toolCounts',p6.get('byTool'))
            if counts is not None:assert actual==counts,(tag,actual,counts)
    p5status=(p5 or {}).get('P5',(p5 or {}).get('p5',(p5 or {}).get('verdict','pending')))
    status='running' if meta and not completed else 'not_executed' if not meta else 'fail' if (effective is not None and effective<50) else 'pending'
    assessments.append(dict(task,independentP5=p5status,P5Evidence=p5,P6=status,effectiveP6=effective,
                            P6Evidence=p6,rawReturnedUpperBound=len(items) if completed else None,
                            tracePhase='completed' if completed else 'running' if meta else 'queued',
                            trace=str(directory/'trace.jsonl'),rawReturnedIds=list(items)))
topic=Path('/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt')
prior=audit/'project_topics.before-reserved.txt'
assert topic.read_bytes().startswith(prior.read_bytes())
rows=[json.loads(line) for line in topic.read_text().splitlines() if line and not line.startswith('#')]
history=read(audit/'history-scan.json')
bank=Path('/Users/cool/.codex/visualizations/2026/11/27/01a21d4b-86ba-73a0-b1c4-477d380ae305/prompt_excerpt.txt')
assert sha(bank)==history['sha']
revisions={}
for number,row in enumerate(rows,1):
    assert row['seq']==number
    assert row['revision']==revisions.get(row['topicId'],0)+1
    revisions[row['topicId']]=row['revision']
own=[row for row in rows if row['projectId']=='adc-018']
result={
 'schemaVersion':1,
 'project':{'id':'adc-018','path':str(root),'name':'双边质量匹配学习台','domain':'AI Infra 与底层算法',
            'snapshotSha256':base['snapshotSha256'],'stack':['Python 3.9+ 标准库','C++20','macOS ARM64'],
            'subdirections':['分布式训练数值一致性与训练状态弹性迁移','流式 Parser 任意切分状态机','C/C++/Rust 极限性能优化','无提示统计不变量排障']},
 'requestedCounts':{'0-1代码生成':6,'Feature迭代':6},
 'formattedPrompt':{'path':str(root/'adc-018_提示词_1210.md'),'sha256':doc['sha256'],
                    'counts':{'0-1代码生成':6,'Feature迭代':6},'status':'formatted_pending_qualification','assessments':assessments},
 'candidateCounts':{'0-1代码生成':0,'Feature迭代':0},
 'qualifiedCounts':{'0-1代码生成':0,'Feature迭代':0},
 'tasks':[],'researchGoals':[],'historicalTasks':[],
 'suiteStatus':'not_qualified' if all(row['effectiveP6'] is not None for row in assessments) else 'pending_qualification',
 'reviewSummary':dict(Counter(row['independentP5'] for row in assessments)),
 'auditIndex':str(audit/'audit-index.md'),
 'executorProvenance':str(audit/'executor-provenance.json'),
 'checks':{'unit':{'tests':9,'status':'pass','log':'baseline.log'},'nativeSanitizer':{'tests':6,'status':'pass','log':'baseline.log'},
           'multiprocess':{'status':'pass','log':'baseline.log'},'cli':{'status':'pass','logs':['cli-solve.json','cli-train.json','cli-report.json']}},
 'references':{'budgets':'reference-measurements.json','initialProbes':'probes.json','followupProbes':'probes-round2.json',
                'scopeLimit':'微型研究原型只证明所记录的阶段，完整契约覆盖以独立审查为准'},
 'history':{'txtRecords':history['count'],'snapshotList':history['platform'],'snapshotDetails':history['details'],'liveScope':'platform-check.md','semantic':'dedup.md'},
 'projectTopicBank':{'path':str(topic),'topicId':own[-1]['topicId'],'status':own[-1]['status'],'revision':own[-1]['revision'],
                     'projects':len({x['topicId'] for x in rows}),'events':len(rows),'shaBefore':sha(prior),'shaAfter':sha(topic),'log':'topic-bank.log'},
 'promptBank':{'path':str(bank),'recordsBefore':history['count'],'recordsAfter':history['count'],'added':0,
               'shaBefore':history['sha'],'shaAfter':sha(bank),'status':'no_complete_qualified_candidate'},
}
(audit/'acceptance.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+chr(10))
for row in assessments:print(row['id'],row['independentP5'],row['P6'],row['effectiveP6'],row['tracePhase'])
