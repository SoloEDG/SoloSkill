# coding: utf-8
from pathlib import Path
import json,hashlib,os,tempfile
from datetime import datetime
from zoneinfo import ZoneInfo
audit=Path(__file__).resolve().parent
root=audit.parents[1]/'adc-019'
bank=Path('/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt')
def event(status):
 lock=bank.with_suffix('.txt.lock')
 fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.close(fd)
 try:
  before=bank.read_bytes()
  rows=[json.loads(s) for s in before.decode().splitlines() if s and not s.startswith('#')]
  for n,row in enumerate(rows,1):assert row['seq']==n
  old=[r for r in rows if r['projectId']=='adc-019']
  if not old:assert not root.exists()
  row=dict(seq=len(rows)+1,topicId='adc-019-gaussian-posterior-learning',revision=len(old)+1,projectId='adc-019',name='高斯后验学习台',projectPath=str(root),domain='AI Infra 与底层算法',
    subdirections=['分布式训练数值一致性与训练状态弹性迁移','流式 Parser 任意切分状态机','C/C++/Rust 极限性能优化','无提示统计不变量排障'],
    stack='Python标准库+C++20，本机CPU',purpose='由带观测精度的特征和连续响应构建参数后验，提供可核对的预测不确定性',
    inputs=['特征向量、响应、观测精度','正定先验精度及自然参数'],outputs=['后验精度、均值和协方差','预测均值和方差'],
    workflow=['增量接纳观测','形成似然信息','与先验合并','正定求解与预测'],
    capabilities=['观测解析','原生正定求解','后验训练','预测不确定性'],
    contracts=['先验只纳入一次','观测精度为正','不可表示或非正定状态拒绝发布'],
    status=status,reason='真实工程生命周期登记',updatedAt=datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(),
    sources=[str(audit/'capacity.md'),'https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.BayesianRidge.html'],
    auditPath=str(audit),relatedTopicIds=[],dedup={'sha256':hashlib.sha256(before).hexdigest(),'coveredThrough':len(rows),'closest':['adc-016-delayed-feedback-training-replay','adc-018-mass-coupling-learning'],'conclusion':'后验精度与联合预测不确定性，不是迟到标签点预测或双边质量耦合'})
  after=before+(json.dumps(row,ensure_ascii=False)+chr(10)).encode()
  (audit/('topics-before-'+status+'.txt')).write_bytes(before)
  with tempfile.NamedTemporaryFile(dir=bank.parent,delete=False) as f:f.write(after);name=f.name
  os.replace(name,bank)
  assert bank.read_bytes()==after
  with (audit/'topic-bank.log').open('a') as f:f.write(json.dumps({'status':status,'seq':row['seq'],'revision':row['revision'],'shaBefore':hashlib.sha256(before).hexdigest(),'shaAfter':hashlib.sha256(after).hexdigest()},ensure_ascii=False)+chr(10))
 finally:lock.unlink()
if __name__=='__main__':
 import sys
 event(sys.argv[1])
