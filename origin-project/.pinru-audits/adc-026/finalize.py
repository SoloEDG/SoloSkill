from pathlib import Path
import json,hashlib,re
A=Path(__file__).resolve().parent;P=A.parent.parent/'adc-026'
h=lambda b:hashlib.sha256(b).hexdigest()
acc=json.loads((A/'acceptance.json').read_text());m=json.loads((A/'manifest.json').read_text())
assert (A/'reviews/FINAL_REVIEW.md').is_file()
assert all(h((P/s).read_bytes())==v and h((A/'baseline'/s).read_bytes())==v for s,v in m['files'].items())
doc=Path(acc['formattedPrompt']['path']);assert h(doc.read_bytes())==acc['formattedPrompt']['sha256']
acc['status']='formatted_document_delivered_qualification_not_met'
acc['review'].update(status='completed_with_unresolved_gates',verdict='not_qualified',report='reviews/FINAL_REVIEW.md',blindReport='reviews/BLIND_REVIEW.md',scope='two independent pilot solves plus blind review; final12 reader check; no12 full solves')
acc['pilotEvidence']=[]
for n,levels in [('R01',('不足困难','困难','不足困难')),('R02',('不足困难','不足困难','不足困难'))]:
 c=json.loads((A/f'{n}-count.json').read_text())
 acc['pilotEvidence'].append({'id':n,'baselineSha256':m['sha256'],'promptSha256':h((A/'pilots'/f'{n}.md').read_bytes()),'prompt':'pilots/'+n+'.md','solution':'solutions/'+n,'model':c['model'],'rawTraces':'traces/'+n,'countReport':n+'-count.json','p6Workload':{'returnedOuterUpperBound':c['allReturnedUniqueUpperBound'],'independentEffectiveCalls':c.get('independentEffectiveCalls'),'excluded':c.get('purePollingExcluded'),'verdict':'fail_below50' if c.get('independentEffectiveCalls',100)<50 else 'pending','review':'reviews/FINAL_REVIEW.md'},'p5Dimensions':{k:{'level':v,'verdict':'pass' if v=='困难' else 'fail'} for k,v in zip(('H1','H2','H3'),levels)},'p5Verdict':'fail','allTargetsAcceptance':'see independent FINAL_REVIEW; partial measured results do not establish complete qualification','status':'rejected_as_difficult_pilot','answersMerged':False})
 acc['pilotEvidence'][-1]['p6Workload'].update(uncertainWithheld=c['uncertainWithheld'],effectiveUpperIncludingUncertain=c['effectiveUpperIncludingUncertain'],countsAreConservativeLowerBound=True,toolBreakdown={'exec':c['independentEffectiveCalls']})
 acc['pilotEvidence'][-1]['allTargetsAcceptance']='supplied numerical and resource suite passes; limited generator, known extreme norm/final-evidence defects remain' if n=='R01' else 'numerical suite passes; resource fail: 128 scaled wide prior1e-12 timing ratio1.108659631; no retry'
for x in acc['formattedPrompt']['items']:
 x['readerReview']={'status':'performed_unresolved','report':'reviews/FINAL_REVIEW.md','scope':'independent readback for each final item; ambiguities and budget provenance unresolved'}
 x['p6Workload']={'status':'not_executed_for_this_final_prompt_hash','effectiveCalls':None}
 x['qualified']=False
 if x['id'] in ('optimize-01','optimize-04'):
  x['relatedPilot']='R01' if x['id']=='optimize-01' else 'R02'
  x['evidenceLimit']='pilot text differs; no P5/P6 or all-target pass inherited by final wording'
acc['knownBaselineDefects']=[{'id':'graph_identity_collision','evidence':'logs/cache-gap.json; reviews/BLIND_REVIEW.md','status':'retained_real_gap'},{'id':'overflow_true_linear_residual','evidence':'probes/blind_review_probe.cpp; reviews/BLIND_REVIEW.md section4','status':'retained_not_universal_correctness_oracle'},{'id':'stale_final_gradient_report','evidence':'probes/blind_review_probe.cpp; reviews/BLIND_REVIEW.md section4','status':'retained; independent final evidence required'}]
bank=Path('/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt');br=bank.read_bytes();rows=[json.loads(s) for s in br.decode().splitlines() if s and not s.startswith('#')]
assert [r['seq'] for r in rows]==list(range(1,len(rows)+1))
for tid in {r['topicId'] for r in rows}:
 assert [r['revision'] for r in rows if r['topicId']==tid]==list(range(1,sum(r['topicId']==tid for r in rows)+1))
own=[r for r in rows if r['topicId']==acc['projectTopicBank']['topicId']][-1]
events=[json.loads(s) for s in (A/'registry-events.jsonl').read_text().splitlines()]
acc['projectTopicBank'].update(path=str(bank),status=own['status'],revision=own['revision'],events=len(rows),projects=len({r['topicId'] for r in rows}),sha256=h(br),lastAppendBefore=events[-1]['before'],lastAppendAfter=events[-1]['after'])
pb=Path(acc['promptBank']['path']);data=pb.read_bytes();acc['promptBank']['afterSha256']=h(data)
assert h(data)==acc['promptBank']['beforeSha256'],'prompt bank changed concurrently: inspect instead of overwriting'
acc['promptBank']['semanticDedupStatus']='research screening and full1202 text precheck; complete12 per-goal semantic qualification pending; not archived'
(A/'acceptance.json').write_text(json.dumps(acc,ensure_ascii=False,indent=2)+'\n')
integrity={'sourceSnapshotSha256':m['sha256'],'sourceFiles':len(m['files']),'sourceUnchanged':True,'frozenCopyMatches':True,'promptPath':str(doc),'promptSha256':h(doc.read_bytes()),'promptBytes':len(doc.read_bytes()),'formattedCount':12,'candidateCount':0,'qualifiedCount':0,'topicBank':acc['projectTopicBank'],'promptBank':acc['promptBank'],'submissions':0}
(A/'integrity-final.json').write_text(json.dumps(integrity,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':acc['status'],'counts':acc['counts'],'sourceUnchanged':True,'topicBank':acc['projectTopicBank']},ensure_ascii=False))
