# coding: utf-8
import json, hashlib, os, shutil
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
B=Path('/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt')
A=Path(__file__).parent
status=__import__('sys').argv[1]
lock=B.with_suffix('.lock')
fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
try:
 old=B.read_bytes(); rows=[json.loads(l) for l in old.decode().splitlines() if l.strip() and not l.startswith('#')]
 rev={}
 for i,r in enumerate(rows,1):
  assert r['seq']==i
  rev[r['topicId']]=rev.get(r['topicId'],0)+1
  assert rev[r['topicId']]==r['revision']
 tid='adc-020-competing-risk-survival-learning'
 prev=[r for r in rows if r['topicId']==tid]
 r=dict(prev[-1]) if prev else dict(topicId=tid,projectId='adc-020',name='竞争风险生存训练台',projectPath=str(A.parent.parent/'adc-020'),domain='AI Infra 与底层算法',subdirections=['分布式训练数值一致性与训练状态弹性迁移','无提示统计不变量排障','流式 Parser 任意切分状态机'],stack='Python 3.9 标准库，macOS ARM64 CPU',purpose='按延迟入组及右删失的风险暴露学习互斥事件发生强度，联合预测无事件生存和各事件累计发生概率',inputs=['入组时间、退出时间、事件类型、观察权重','时间分段及各风险的对数强度'],outputs=['条件似然与梯度、训练状态','生存与各事件的累计概率、暴露诊断'],workflow=['字节记录接纳','观察验证及队列发布','编译暴露区间','似然训练','联合风险预测及校准'],capabilities=['增量记录解析','版本化队列接纳','时间暴露编译','生存似然数值核','多进程训练','竞争事件概率预测','风险暴露诊断','模型检查点'],contracts=['竞争事件互斥且共享同一生存质量','入组之前不计暴露','删失只终止观察不构成事件','分片结果与统一观察口径绑定'],sources=[str(A/'capacity.md'),'https://lifelines.readthedocs.io/en/latest/fitters/univariate/PiecewiseExponentialFitter.html','https://lifelines.readthedocs.io/en/latest/fitters/univariate/AalenJohansenFitter.html'],auditPath=str(A),relatedTopicIds=[],dedup=dict(sha256=hashlib.sha256(old).hexdigest(),coveredThrough=len(rows),closest=['adc-016-delayed-feedback-training-replay','adc-019-gaussian-posterior-learning','adc-017-monotone-alignment-training'],conclusion='风险暴露/删失及竞争事件联合概率；非时点特征关联、参数后验或符号路径对齐。全库23事件14身份已核对，独立初审同意项目级不同；逐题不继承。'))
 if prev and prev[-1]['status']==status: raise SystemExit('idempotent')
 r.update(seq=len(rows)+1,revision=len(prev)+1,status=status,reason={'reserved':'全状态题材核对后预留，工程尚未创建','building':'预留成功后开始实现','baseline_ready':'冻结快照项目级运行验证完成；题集仍未合格'}[status],updatedAt=datetime.now(ZoneInfo('Asia/Shanghai')).isoformat())
 new=old+(json.dumps(r,ensure_ascii=False)+'\n').encode()
 backup=B.parent/'backups'/('adc020-before-'+str(r['seq'])+'.txt');backup.parent.mkdir(exist_ok=True);backup.write_bytes(old)
 tmp=B.with_suffix('.tmp');tmp.write_bytes(new);os.replace(tmp,B)
 assert B.read_bytes().startswith(old)
 out=dict(before=hashlib.sha256(old).hexdigest(),after=hashlib.sha256(new).hexdigest(),projects=len(set(x['topicId'] for x in rows+[r])),events=len(rows)+1,event=r)
 (A/('topic-'+status+'.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2));print(json.dumps(out,ensure_ascii=False))
finally:
 os.close(fd);lock.unlink()
