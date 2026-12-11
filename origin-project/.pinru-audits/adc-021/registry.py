# -*- coding: utf-8 -*-
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import json,hashlib,os,sys,collections
ROOT=Path('/Users/cool/work/self-project/solo/SoloSkill/origin-project')
AUDIT=ROOT/'.pinru-audits/adc-021'
BANK=Path('/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt')
TOPIC='adc-021-distributed-contrastive-training'
def update(status,reason):
 lock=Path(str(BANK)+'.lock');fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 try:
  old=BANK.read_bytes();rows=[json.loads(s) for s in old.decode().splitlines() if s and not s.startswith('#')]
  assert [r['seq'] for r in rows]==list(range(1,len(rows)+1))
  own=[r for r in rows if r['topicId']==TOPIC]
  assert all(r['topicId']==TOPIC for r in rows if r['projectId']=='adc-021')
  if own:r=dict(own[-1])
  else:
   r=dict(topicId=TOPIC,projectId='adc-021',name='分布式对比学习训练引擎',projectPath=str(ROOT/'adc-021'),domain='AI Infra 与底层算法',subdirections=['分布式训练数值一致性与训练状态弹性迁移'],stack='Python 3.9+/NumPy 2.0.2，CPU真实多进程；Linux干净容器用于先导隔离',
    purpose='成对输入分片编码后比较全局正负样本，将远端特征贡献传回所属编码进程，形成可与单进程完整批次核对的训练更新',
    inputs=['带发生身份及两侧实体身份的成对向量','批次边界、任意长度分片及模型版本','双塔参数、温度、优化器与随机状态'],
    outputs=['双向对比损失与各参数梯度','每步双塔参数、温度和优化器状态','特征交换/梯度回传轨迹及检查点'],
    workflow=['身份登记','批次及分片调度','双塔编码','跨进程特征交换','全局双向目标','特征梯度回传所属进程','参数梯度汇合与优化器提交'],
    capabilities=['配对身份登记与冲突验证','尾批及空分片调度','随机双塔前反向','带步号的跨进程特征交换','稳定双向对比目标','远端键与本地锚点梯度归属','Adam状态与完整步检查点'],
    contracts=['发生身份不重不漏，实体重复不自动视为重传','全局负样本参与两侧编码器梯度','任意不等长/空分片与全批结果相符','失败步骤不发布部分参数','检查点恢复后完整优化器状态一致'],
    sources=['https://arxiv.org/abs/2304.08480','https://github.com/IDEA-Research/DisCo-CLIP/blob/main/disco/gather.py',str(AUDIT/'capacity.md')],
    auditPath=str(AUDIT),relatedTopicIds=[],
    dedup=dict(sha256=hashlib.sha256(old).hexdigest(),coveredThrough=len(rows),closest=['adc-011-historical','adc-018-mass-coupling-learning','adc-022-dp-training-execution-and-accounting'],conclusion='历史梯度积累处理可分损失；质量耦合处理双边边际优化；DP按逐样本裁剪加噪。当前目标是全局负样本引入的跨输入导数与发生/实体身份；非三者的名词替换。原生注意力旧身份依用户删除指令已清除，不继承旧证据。12题容量尚待先导。'))
  if own and r['status']==status and r['reason']==reason:return
  r.update(seq=len(rows)+1,revision=len(own)+1,status=status,reason=reason,updatedAt=datetime.now(ZoneInfo('Asia/Shanghai')).isoformat())
  new=old+json.dumps(r,ensure_ascii=False).encode()+b'\n'
  backups=BANK.parent/'backups';backups.mkdir(exist_ok=True)
  (backups/('contrastive-adc021-before-%d.txt'%r['seq'])).write_bytes(old)
  tmp=BANK.with_name(BANK.name+'.contrastive.tmp');tmp.write_bytes(new);os.replace(tmp,BANK)
  assert BANK.read_bytes().startswith(old)
  evidence=dict(status=status,seq=r['seq'],revision=r['revision'],before=hashlib.sha256(old).hexdigest(),after=hashlib.sha256(new).hexdigest(),events=len(rows)+1,projects=len({x['topicId'] for x in rows}|{TOPIC}))
  with (AUDIT/'registry-events.jsonl').open('a') as f:f.write(json.dumps(evidence,ensure_ascii=False)+'\n')
  print(json.dumps(evidence,ensure_ascii=False))
 finally:os.close(fd);lock.unlink()
if __name__=='__main__':update(sys.argv[1],sys.argv[2])
