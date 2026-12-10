# coding: utf-8
import json,hashlib,shutil,difflib
from pathlib import Path
A=Path(__file__).parent;ROOT=A.parent;P=ROOT.parent.parent/'adc-020';doc=P/'adc-020_提示词_1210.md'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2))
g=json.loads((A/'goals.json').read_text());assert len(g)==12;assert doc.read_bytes()==(A/'draft.md').read_bytes()
m=json.loads((ROOT/'manifest.json').read_text());assert all(sha(P/n)==h for n,h in m['files'].items())
base=json.loads((A/'baseline-probe.json').read_text());assert len(base)==12 and all(x['cohortAfterFailure']==0 for x in base)
bs=Path('/Users/cool/.codex/visualizations/2026/11/27/01a21d4b-86ba-73a0-b1c4-477d380ae305/prompt_excerpt.txt')
old=ROOT/'round1-acceptance.json'
if not old.exists():shutil.copyfile(ROOT/'acceptance.json',old)
a=json.loads(old.read_text())
records=[]
for i,t in enumerate(g):
 records.append(dict(id=t['id'],title=t['title'],category='Feature迭代',platformTaskType='功能开发',subdirection='分布式训练数值一致性与训练状态弹性迁移',status='formatted_pending_qualification',difficulty='待独立复核，题面标签仅为目标等级',baselineSha256=m['sha256'],promptSha256=hashlib.sha256(t['prompt'].encode()).hexdigest(),baselineEvidence=base[i],objectives=[dict(dimension='core_training_function',status='not_executed'),dict(dimension='numeric_boundary_or_reliability',status='not_executed'),dict(dimension='performance_and_memory',status='pending_reference_freeze_and_measurement',reference='题面逐题规定的同语义高精度或合法分组参照；本轮未实现冻结，故没有预算达标证据')],p5Dimensions=[dict(dimension=h,level='待验证',verdict='pending',report=str(A/'document-review-v2.md')) for h in ['H1','H2','H3']],p5Limitation='文档盲审存在简单完整方案/困难不足反证，详见报告；不得把字段pending误读为未发现风险或pass',p9=dict(verdict='pending_runtime_evidence',report=str(A/'document-review-v2.md')),p6Workload=dict(status='not_executed',effectiveCalls=None,trace=None,note='旧先导11/8次结果不继承给新题；不得计出题/审题/基线探测调用'),dedup=dict(status='partial_semantic_review_no_direct_batch_duplicate',report=str(A/'dedup-review-v2.md')),dependenciesOnOtherTasks=False,qualificationBlockers=['同语义参照尚未冻结与实测','H1/H2/H3逐维困难证据未通过','P9独立结果未实跑','独立干净环境完整解题及P6>=50未执行','TXT及平台完整历史语义覆盖尚不足']))
js(A/'formatted-tasks.json',records)
common=[]
for i in range(12):
 for j in range(i+1,12):
  mm=difflib.SequenceMatcher(None,g[i]['prompt'],g[j]['prompt'],autojunk=False).find_longest_match(0,len(g[i]['prompt']),0,len(g[j]['prompt']))
  common.append(dict(a=g[i]['id'],b=g[j]['id'],longestExactChars=mm.size,fragment=g[i]['prompt'][mm.a:mm.a+mm.size]))
js(A/'public-fragment-check.json',sorted(common,key=lambda x:-x['longestExactChars']))
a['batchStatus']='formatted_pending_qualification'
a['requestedCounts']={'Feature迭代':12};a['categoryPlanStatus']='12题均为新增既有训练工作流的Feature；旧8/2/2研究假设不沿用'
a['counts'].update(formattedPrompts=12,writtenCandidates=0,qualified=0,requestedGap=12)
a['formattedPrompt']=dict(path=str(doc),sha256=sha(doc),counts={'Feature迭代':12},status='formatted_pending_qualification',records=str(A/'formatted-tasks.json'),codeSnapshotSha256=m['sha256'],sourceManifest=str(ROOT/'manifest.json'),sourceScope='原冻结17工程文件不变；题面独立hash；没有将当前题答案写入工程',formatCheck=dict(status='pass',log=str(A/'format-check.log')),unmet=['逐题预算来源冻结及实测','P5逐维困难核验','P6逐题隔离实跑和调用复算','P9独立结果实跑','完整历史去重'])
a['qualifiedCounts']={'Feature迭代':0};a['tasks']=[]
a['promptBank'].update(after=sha(bs),added=0,status='formatted_only_not_eligible_no_append')
a['review']['promptReview']=dict(independent=True,reviewer='/root/document_review_round2',verdict='not_qualified',report=str(A/'document-review-v2.md'))
a['uncompleted']=['12题逐题预算/P5/P6/P9验收尚未完成','TXT全历史及平台844条完整详情语义查重未完成','达到成文资格后题目TXT归档']
a['round2']=dict(trigger='用户明确继续要求完成根目录提示词文档；采用技能定义的格式完成待资格核验状态，未放宽合格门槛',formattedCount=12,qualifiedCount=0,record=str(A/'formatted-tasks.json'),researchPilotGate='旧先导失败事实不变；当前仅交付题面文档，不声称整批候选扩展验收通过',priorAcceptance=str(old))
js(ROOT/'acceptance.json',a)
oldcap=ROOT/'round1-capacity.md'
if not oldcap.exists():shutil.copyfile(ROOT/'capacity.md',oldcap)
summary='''# adc-020 当前状态（本轮文档交付）

根目录已写齐12条Feature迭代标准题面，路径adc-020_提示词_1210.md。当前资格仅为**格式完成待资格核验**，不是成文候选/合格题集。格式及1202条TXT文字预检通过，13基线测试复跑通过，原17文件源码冻结hash不变。题面和源码独立hash。

本轮依据用户明确要求完成提示词文档，以及技能acceptance.md允许“写齐指定数量的题面可按标准版式放根目录”的状态交付。先导未通过的原始事实不变；没有宣称扩批验收门槛已通过。

## 本轮12题与原始状态
'''
for t in records:summary+='- '+t['id']+' '+t['title']+'：格式完整，预算/P5/P6/P9未完成，合格否。\n'
summary+='''
各题核心目标、当前实际输入拒收/最近可运行入口、题面hash、独立质量目标、P6=null及未完成项详见round2/formatted-tasks.json。所有新题从原冻结基线独立起步，不能继承其他题实现；题中需要的新模型均属于该题交付，不是前置做完另一题。

类别变为12条Feature迭代，旧8开发/2诊断/2优化仅研究计划已撤销；没有制造不存在的Bug或优化瓶颈。新题均加入与本题数值训练相连的实际多进程数据所有权约束；独立审查不以分布式措辞自动认可H3。H3简单完整方案反证保留，不能称困难证据齐备。

逐题预算目前采用同语义独立参照的相对上限，参照尚未实现冻结，**预算来源资格不足**，故这些题不计成文候选，不进TXT。不能引用旧先导36/14ms或现有精确事件47ms冒充新模型预算。后续需先实现冻结正确独立参照，实测后决定预算及候选取舍。

已撤换06旧组招募目标，删除03/05与11重复的支持范围子目标，明确08复发语义、09自带环境、10校准距离及12分区边界。第二版66对比较与旧先导对照未见直接整体重复；全文语义和平台未覆盖范围仍保留。独立报告round2/document-review-v2.md和dedup-review-v2.md。未执行新12题解题，P6全部null；旧先导11/8次不能继承。

本轮题目库新增0，项目题材仍baseline_ready，不新增身份。当前格式12/成文0/合格0，尚缺12道合格题。未向平台提交，无90%统计结果。以下为上一轮原始历史记录，涉及“当前0题”的表述以本轮状态为准。

---

'''
(ROOT/'capacity.md').write_text(summary+oldcap.read_text())
(ROOT/'delivery-status.md').write_text('''# adc-020 文档交付状态
已交付根目录 adc-020_提示词_1210.md，12条Feature迭代，格式检查通过；原工程13测试复跑通过。
当前：格式完整12，成文候选0，合格0；旧两先导P5/P6失败仍保留。
不能宣称全部满足困难题技能：12题预算参照尚未冻结实测，P5仍有简单方案反证，P6均未执行，P9尚未实跑，TXT和平台全历史语义覆盖不足。
题目TXT新增0，项目题材状态baseline_ready不变。所有状态见acceptance.json，逐题见round2/formatted-tasks.json，独立审查/查重/格式/运行证据见round2目录。
''')
js(A/'delivery-manifest.json',dict(prompt=sha(doc),code=m['sha256'],files={str(p.relative_to(A)):sha(p) for p in sorted(A.iterdir()) if p.is_file() and p.name!='delivery-manifest.json'},txtAfter=sha(bs)))
print(json.dumps(dict(prompt=str(doc),sha256=sha(doc),formatted=12,candidates=0,qualified=0,txtAdded=0,maxCommonExactChars=max(x['longestExactChars'] for x in common)),ensure_ascii=False))
