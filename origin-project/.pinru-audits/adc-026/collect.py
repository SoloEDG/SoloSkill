from pathlib import Path
import subprocess,json,time,hashlib
A=Path(__file__).resolve().parent
for _ in range(30):
 if all((A/'logs'/f'{n}-exit.json').exists() for n in ('R01','R02')):break
 time.sleep(20)
else:raise RuntimeError('trial still running; preserve evidence and inspect rather than terminating it')
for n in ('R01','R02'):
 c='adc026-native-'+n.lower()
 for kind,remote in [('solutions','/work/.'),('traces','/root/.codex/sessions/.')]:
  d=A/kind/n;d.mkdir(parents=True,exist_ok=True)
  subprocess.run(['docker','cp',c+':'+remote,str(d)],check=True)
 calls={};returned=set();models=set()
 for f in sorted((A/'traces'/n).rglob('*.jsonl')):
  for line in f.read_text().splitlines():
   r=json.loads(line);p=r.get('payload',{})
   if r.get('type')=='turn_context' and p.get('model'):models.add(p['model'])
   if r.get('type')!='response_item':continue
   cid=p.get('call_id')
   if not cid:continue
   if p.get('type') in ('custom_tool_call','function_call'):
    calls[cid]={'call_id':cid,'tool':p.get('name'),'input':p.get('input',p.get('arguments','')),'trace':str(f.relative_to(A))}
   if p.get('type') in ('custom_tool_call_output','function_call_output'):returned.add(cid)
 matched=[dict(v,returned=True) for k,v in calls.items() if k in returned]
 report={'task':n,'model':sorted(models),'allReturnedUniqueUpperBound':len(matched),'calls':matched,'missingReturns':[k for k in calls if k not in returned],'status':'independent_recount_pending; author/infrastructure/review calls excluded'}
 (A/f'{n}-count.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 print(n,'returned outer IDs upper bound',len(matched),flush=True)
 for name,source in [('submitted-'+n,A/'solutions'/n),('trace-'+n,A/'traces'/n)]:
  subprocess.run(['docker','cp',str(source),'adc026-native-review:/work/'+name],check=True)
doc=Path('/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-026/adc-026_提示词_1212.md')
subprocess.run(['docker','cp',str(doc),'adc026-native-review:/work/FINAL_PROMPTS.md'],check=True)
prompt='''Your independent BLIND_REVIEW.md is saved and must remain unchanged. Do one focused final follow-up; do not repair any source or rerun the general design review.
1. Independently recount unique completed outer call IDs paired with returns in trace-R01 and trace-R02. One code-mode exec counts once even when it invokes multiple tools or commands. Exclude pure polling/configuration, list uncertain/mixed calls, never combine tasks or author/reviewer calls. The collection requires all H1/H2/H3 difficult AND at least 50 genuine calls per complete solve; report actual counts/IDs and task completion separately.
2. Inspect submitted-R01/SOLUTION.md and submitted-R02/SOLUTION.md. Run each supplied ordinary tests plus task-specific acceptance tests/benchmark once if available; do not repair or silently modify fixtures. Check what is actually covered, failures/omissions and measurement comparison fairness, not only the solver's self-report. Carry forward original blind H1/H2/H3 verdicts. Assess whether final-gradient and extreme true-residual defects affect submitted acceptance evidence; do not invent a new large probe suite. No solution will be merged into frozen baseline.
3. FINAL_PROMPTS.md is a complete 12-item requested document, not qualified candidates. It has 6 Feature iterations, 5 optimizations, 1 bug fix. It is different text from pilot drafts: do not transfer pilot pass evidence as if prompt hashes matched. Do a concise independent reader check for EACH final item using only FINAL_PROMPTS.md plus original baseline README: read back symptom, input/timing, outputs, failure contract and measurement boundary; mark concrete unresolved ambiguity, unverifiable budget, or implementation hint. A compact table is sufficient. Do not implement or trial the remaining ten questions, and do not claim all twelve P5/P6 were run. Record the distinction between a complete document and a qualified collection.
Save FINAL_REVIEW.md with counts/IDs, actual acceptance status, carried-forward P5 results, and all twelve reader outcomes. Keep full raw test/benchmark logs. Be concise and candid.'''
with (A/'logs/followup-trace.jsonl').open('w') as out,(A/'logs/followup-stderr.log').open('w') as err:
 r=subprocess.run(['docker','exec','-i','-w','/work','adc026-native-review','codex','exec','resume','--last','--json','--ignore-user-config','--ignore-rules','--skip-git-repo-check','--dangerously-bypass-approvals-and-sandbox','--output-last-message','/work/FINAL_FOLLOWUP.md','-'],input=prompt,text=True,stdout=out,stderr=err)
(A/'logs/followup-exit.json').write_text(json.dumps({'exit_code':r.returncode}))
subprocess.run(['docker','cp','adc026-native-review:/work/FINAL_REVIEW.md',str(A/'reviews'/'FINAL_REVIEW.md')],check=True)
subprocess.run(['docker','cp','adc026-native-review:/work/.',str(A/'reviews'/'workspace')],check=True)
print('independent followup completed',r.returncode,flush=True)
