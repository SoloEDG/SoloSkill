# coding: utf-8
from pathlib import Path
import json,hashlib,shutil,platform,subprocess
A=Path(__file__).parent;P=A.parent.parent/'adc-020'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2))
manifest=json.loads((A/'manifest.json').read_text())
assert all(sha(P/n)==h for n,h in manifest['files'].items())
for n in ['pilot-interval','pilot-frailty']:
 d=A/'solutions'/n
 shutil.copytree(Path('/private/tmp/adc020-clean')/n/'repo',d,ignore=shutil.ignore_patterns('__pycache__','.git'),dirs_exist_ok=True)
 js(A/(n+'-final-files.json'),{str(p.relative_to(d)):sha(p) for p in sorted(d.rglob('*')) if p.is_file()})
(A/'third-screen.md').write_text('''# 第三方向独立盲筛摘要
来源：/root/pilot_blind_review 独立执行的第二轮最终返回。仅拿正常冻结工程及该方向描述，未读作者审计或两题实现。
方向：可逆潜在健康状态、两种终末原因、状态相关复查到达率；不规则集合复查、时间强度切换，训练及平滑/预测。
最简单完整方案：把没有复查作为生存信息纳入有限状态连续时间隐马尔可夫传播；复查时纳入状态相关事件密度；缩放前后传播及矩阵指数敏感度可给平滑统计与梯度。
H1/H2有望困难，但H3 fail。伴随敏感度和增广矩阵积分计算同一线性传播及导数，主要差异是算量、内存及误差，尚无足够正确性设计分歧。两个可测错误（省略无复查信息、漏掉复查密度）可检验模型语义，却不能证明H3困难。
结论：研究筛选淘汰；未成文、未做P6、未入库。不是第三道合格题。详细原始结论保留于协作代理轨迹。
''')
(A/'capacity.md').write_text('''# adc-020 项目容量与筛选记录

日期：2026-12-10，Asia/Shanghai。请求量12，不以先导豁免。当前工程基线就绪；两先导完整隔离解题均未达到困难题资格；另一研究方向盲筛淘汰。当前完整根题面0、成文候选0、合格0，12题需求尚未完成。

## 实际环境及来源
macOS26.5.2 ARM64，10核，16GiB，Python3.9.6（标准库工程）；Apple Clang可用但本工程未使用原生内核。Rust未安装。Docker daemon29.8.2可用，现存adc005镜像缺所需解释器，因此本次选择macOS Seatbelt原生进程隔离。最初Node启动器在隔离下abort，随后改为同安装包的官方原生Codex二进制，READY预检及两次完整解题均真实成功。环境/运行证据见logs与isolation-verification.json，不冒充容器验证。

已阅读一手资料（2026-12-10获取）：
- https://lifelines.readthedocs.io/en/latest/fitters/univariate/PiecewiseExponentialFitter.html （0.30.3）：分段发生强度、事件观察及延迟入组为可执行统计建模线索；不复制库代码。
- https://lifelines.readthedocs.io/en/latest/fitters/univariate/AalenJohansenFitter.html （0.30.3）：竞争事件不能直接当普通删失，需联合累计发生概率。
- https://eprints.whiterose.ac.uk/id/eprint/98630/1/Paper_SMMR_reviewed_Accepted.pdf ：选择机制会改变共享风险分布，入组条件必须明确。只作为机制证据，未复制现实样本或完整论文。
- https://chjackson.github.io/msm/reference/msm.html ：不规则复查、未知状态和精确转移有不同观察语义。
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.expm.html ：矩阵指数存在标准成熟实现，不能因矩阵术语直接判难。
未成功读取的两份额外网页/PDF不列为来源证据。外部代码未复用，数据全部自行合成，工程MIT。

## 两级及平台排重
项目库创建前完整覆盖23事件/14身份；逐项语义比较见history-review.md，题目库1202连续可见记录（旧521条原库已省略，不能恢复其不可见全文），所有状态保留。预留/构建/基线事件追加至26事件/15身份，各次带锁、备份、原子替换及原前缀不变回读证据见topic-*.json。
最近adc016：迟到特征和标签关联后点预测/评估，本项目输出基于风险暴露及删失的事件似然与联合发生概率；adc019为参数高斯后验/不确定性，不是事件时间条件概率；adc017为离散符号单调路径，不是连续风险过程。其他14身份均已比较，未仅以名称或语言判新颖。
平台可访问844条，读取六份完整正反样本、关键词检索以及旧809摘要快照；未逐一读取全部844详情，平台全历史查重状态partial。56131的删失调整总体预测质量、56129跨校验段发布、56130负例抽样、56128完整组排序、56132坐标能量、56123方向响应均不能复用。两题具体排重见pilot-dedup-review.md；不把子目标组接纳拆成新题。

## 共同链路与8真实能力
字节接纳 -> 版本化观察发布 -> 时间暴露编译 -> 条件似然贡献 -> 多进程训练/优化器 -> 联合概率预测 + 风险暴露诊断 -> 完整模型恢复。每模块数据/控制职责、接口、所有权和依赖详见architecture.json与baseline-review.md，均在相同demo日志有真实调用；CLI/测试/基准不计模块。
基线真实支持精确事件、右删失、延迟入组、竞争原因；没有先把候选答案写入工程。基线13测试、独立Decimal/随机切分/恢复续训及多进程demo通过。冻结manifest SHA256记录为唯一绑定，解题副本只添加TASK/AGENTS；其他源文件哈希与冻结一致。

## 先导I：复查区间内首次事件的训练和事件归属
方向：流式Parser/统计数值与训练扩展；类型功能开发（Feature迭代）。业务缺口：带last_clear的实际观察被parse拒收，不能表达区间事件；不是未知CLI选项推断。输入为entry,last_clear,exit,cause；输出似然、梯度、训练更新及时间/原因后验。当前精确exit不能替代区间积分。
实际缺口与负载：probe_references.py和logs/reference-budgets.json。2000观察×32段×3原因，同语义纯似然参考五轮中位36.607ms；80ms预算取不超过常规参考2倍并留约6.8ms计时波动余量，不把原47ms精确事件梯度外推为区间预算。预算仅计预载纯似然，梯度/生成/启动不在该性能计时内；完整功能仍必须完成。
职责边界：记录接纳->时间编译->似然/后验->训练接纳，非法观察不得发布/推进步；后验影响潜在时间的训练贡献。
最简单方案与关键选择：独立盲审找出分段闭式积分、条件充分统计与稳定求和，可直接维护同一语义。不同计算路线主要有成本/数值稳定差别；没有足够H3正确性决策。H1不足困难、H2困难、H3不足困难，P5 fail。P9独立结果可成立：后验数值/分区等价、失败时状态不发布、纯似然性能可分别失败，但不抵消P5。
终端证据：原始解题轨迹有批量行为调查、独立积分/微扰、短区间及极小概率探测、修正与多进程回归。完整实跑19测试通过；独立重跑中位14.196ms，损失误差1.665e-16、梯度6.889e-12、分片更新差5.551e-17（对应覆盖范围，不宣称全输入证明）。P6独立复算11次有效调用，原始命令上界12也低于50，fail；不延长已完成轨迹。
状态：rejected_p5_p6。正文只保存项目外pilot-interval.txt，不进根题面/TXT。不可当作当前题量。

## 先导F：共同入组选拔下的组共享风险学习
方向：分布式训练一致性/无提示统计不变量；类型功能开发（Feature迭代）。实际缺口：带cluster的真实成员观察被拒收；现有evaluate按成员独立，不能保留共享潜在风险与共同入组条件。
输入完整组名单、成员entry/exit/cause、theta；输出条件边际似然/梯度/更新与有证据截止的组内风险预测。不是泛化的完整组到齐题；名单接纳只是同一统计目标的前提。
参考与预算：probe_references.py按Gamma积分闭式复算共同入组条件。500组×4成员×32段×3原因，五轮参考中位14.077ms；35ms取常规参考2倍并留约6.8ms波动余量，只计预载组边际纯似然。theta范围/数值精度为候选契约，误差以独立积分/微扰实际核对。
H1：共同入组与共享风险条件交会，独立审查边缘困难；H2：组接纳、训练及预测证据有真实接纳/可见性关系；H3 fail：Gamma共轭给完整闭式，父进程本就持有全量数据，可先核组再分派；未被内存或流式约束排除，不能以分布式措辞制造困难。P9可分别检错似然和预测证据截止，性能独立计时。
实跑：完整21测试，真实多进程等价、独立积分/梯度及预测验证通过覆盖用例；独立基准1.794ms<35ms。P6独立复算8有效调用，fail。完整解题不等于合格题。题面中theta是否训练、组权重、cutoff前entry的范围还有盲审指出的待澄清契约，未偷偷作为验收附加项。
状态：rejected_p5_p6；正文项目外pilot-frailty.txt，不入TXT。

## 调整后的第三方向筛选
信息性复查的多状态连续风险训练：检查时点本身有信息，需联合推导未复查时间与终末风险。panel_reference.py实测100对象×20复查×6状态的常规纯似然中位78.972ms，并验证半群和总概率，但这不是最终题目预算或P6。
独立盲筛发现标准有限状态HMM及矩阵敏感度已有简单完整路径，H1/H2可能困难但H3仍不足；状态数、算法名字和共享参数不能代替正确性设计取舍。先于成文/实跑淘汰，见third-screen.md。未计成文题，更不将其算第三道通过题。

## 后续容量缺口及未执行项
未通过先导门槛，不扩写整批。12题仍缺12道合格题，根目录标准提示词文档尚未生成；根据技能，未写齐指定量前单题草稿只能在项目外。题目库本轮新增0。计划类别8功能开发/2诊断/2优化仅为原始研究容量假设，未证成；不得当作真实任务容量。后续需要重新发现具有困难正确性取舍且高效完整工作量实测>=50的独立目标，逐题再查全状态历史与未读平台详情。没有把常规解析、普通梯度汇总、Gamma相似变体或既有迁移换名凑数。
当前允许诚实交付的是工程基线与筛选失败证据；不能报告整套合格、不能宣称本地通过率或平台90%达标。当前任务未向平台提交任何数据。
''')
modules=[
('observations','parse / Cohort.publish / snapshot','完整观察验证与修订批次发布','Cohort私有版本集合；返回不可变Observation','无；stream发布，timeline消费'),
('stream','RecordStream.feed / finish','任意字节切分UTF8 NDJSON与长度/截断失败边界','尚未完成记录及closed/failed','observations'),
('timeline','Grid.duration / compile','真实时间暴露、事件分段归属','不可变时间网格；返回编译观察','观察只读'),
('objective','evaluate','条件竞争风险似然、梯度、权重和身份贡献','无可变全局状态；Contribution不可变','timeline编译观察'),
('training','State / train_step','真实进程分派、数值汇合、动量单步发布','父进程持有不可变State；worker只读副本','timeline,objective'),
('prediction','predict','条件起点的联合竞争原因概率','只读模型，独立返回概率','State,Grid'),
('diagnostics','exposure_report','加权暴露、事件计数及分段MLE','只读观察与网格；返回诊断','timeline'),
('checkpoint','save / load','训练状态与网格完整性及语义一致恢复','原子文件内容；恢复出新State/Grid','training.State,timeline.Grid')]
architecture=[dict(module=n,interface=i,responsibility=r,stateOwnership=o,dependencies=d,e2eLog=str(A/'logs/baseline-final-demo.log')) for n,i,r,o,d in modules]
js(A/'architecture.json',architecture)
checks=[]
for name,cmd,log in [('compile-unit-integration','make check','baseline-final-check.log'),('e2e-multiprocess-recovery','make demo','baseline-final-demo.log'),('benchmark-memory','make bench','baseline-final-bench.log'),('independent-numeric-cut-recovery','python3 independent_probe.py','independent-probe-final.log')]:
 p=A/'logs'/log
 if not p.exists():p=A/log
 checks.append(dict(name=name,command=cmd,status='pass',exitCode=0,log=str(p),scope='project baseline only'))
research=[]
for name,goal in [('pilot-interval','复查区间内首次事件训练与归属'),('pilot-frailty','共同入组选拔的组共享风险训练与预测')]:
 review=json.loads((A/(name+'-p6-review.json')).read_text())
 research.append(dict(id=name,goal=goal,category='Feature迭代',platformTaskType='功能开发',status='rejected_p5_p6',baselineSha256=manifest['sha256'],promptSha256=sha(A/(name+'.txt')),promptPath=str(A/(name+'.txt')),p5='fail',p9='blind_review_pass',p6Review=str(A/(name+'-p6-review.json')),p6RawReview=review,solverTrace=str(A/'logs'/(name+'-solver.jsonl')),solutionSnapshot=str(A/'solutions'/name),budgetEvidence=str(A/'logs/reference-budgets.json'),independentReview=str(A/'pilot-blind-review.md')))
research.append(dict(id='screen-panel',goal='信息性复查多状态风险学习',status='rejected_h3_before_prompt',p5='fail',p6=dict(status='not_executed',effectiveCalls=None),evidence=str(A/'third-screen.md')))
topic=json.loads((A/'topic-baseline_ready.json').read_text())
acc=dict(schemaVersion=1,batchStatus='incomplete_research_gate_failed',requestedTotal=12,requestedCounts={'功能开发':8,'问题排查与诊断':2,'功能优化':2},categoryPlanStatus='initial research hypothesis, not proven capacity',qualifiedCounts={},counts=dict(researchExplored=3,researchActive=0,researchRejected=3,formattedPrompts=0,writtenCandidates=0,qualified=0,requestedGap=12),project=dict(domain='AI Infra 与底层算法',subdirection=['分布式训练数值一致性与训练状态弹性迁移','无提示统计不变量排障','流式 Parser 任意切分状态机'],stack='Python3.9.6 standard library, macOS ARM64 CPU',path=str(P),snapshotSha256=manifest['sha256'],baselineRevision='manifest.json',capacityLog=str(A/'capacity.md')),architecture=architecture,isolation=dict(status='verified_known_sensitive_paths_denied',report=str(A/'isolation-verification.json'),initialManifests=[str(A/(n+'-initial-files.json')) for n in ['pilot-interval','pilot-frailty']],note='Not an all-host-files whitelist; actual known skills/audit/author/other-answer paths denied. No remote tools present in solver traces.'),checks=checks,projectTopicBank=dict(path='/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt',topicId=topic['event']['topicId'],revision=3,status='baseline_ready',projects=topic['projects'],events=topic['events'],before=json.loads((A/'topic-reserved.json').read_text())['before'],after=topic['after'],evidence=str(A/'topic-baseline_ready.json')),promptBank=dict(path='/Users/cool/.codex/visualizations/2026/11/27/01a21d4b-86ba-73a0-b1c4-477d380ae305/prompt_excerpt.txt',before='98419cb45f26a90c75ca9029ad21465d9b50c71bcfe645f929f5f9226f45e3db',after=sha(Path('/Users/cool/.codex/visualizations/2026/11/27/01a21d4b-86ba-73a0-b1c4-477d380ae305/prompt_excerpt.txt')),records=1202,added=0,status='not_eligible_no_append'),platformDedup=dict(status='partial',liveAccountRecords=844,report=str(A/'platform-review.md'),allDetailsRead=False),review=dict(author='/root',reviewer='/root/baseline_review',independent=True,verdict='baseline_pass_only',report=str(A/'baseline-review.md')),researchGoals=research,formattedPrompt=None,tasks=[],historicalTasks=[],platformSubmission=dict(submitted=0,passed=0,rate=None,ninetyPercentTargetReached=False),uncompleted=['12独立困难题容量未证成','根目录12题标准题面文档未生成','全批逐题P5/P6/P9及独立解题验收','平台844完整详情全历史查重','达到成文资格后题目TXT入库'])
js(A/'acceptance.json',acc)
js(A/'log-manifest.json',{str(p.relative_to(A)):sha(p) for p in sorted(A.rglob('*')) if p.is_file() and p.name not in ['log-manifest.json'] and 'solutions' not in p.parts})
print(json.dumps(dict(snapshot=manifest['sha256'],projectFiles=len(manifest['files']),counts=acc['counts'],topicProjects=topic['projects'],topicEvents=topic['events']),ensure_ascii=False))
