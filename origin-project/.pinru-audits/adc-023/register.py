# coding: utf-8

import json, pathlib, hashlib, os, datetime, shutil, sys
A=pathlib.Path(__file__).parent
P=pathlib.Path('/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt')
def sha(b):return hashlib.sha256(b).hexdigest()
lock=P.with_suffix('.txt.lock'); fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
try:
 raw=P.read_bytes(); rows=[json.loads(s) for s in raw.decode().splitlines() if s and not s.startswith('#')]
 rev={}
 for i,r in enumerate(rows,1):
  assert r['seq']==i
  rev[r['topicId']]=rev.get(r['topicId'],0)+1;assert r['revision']==rev[r['topicId']]
 tid='adc-023-asynchronous-recurrent-trajectory-training'
 previous=[r for r in rows if r['projectId']=='adc-023']
 assert not previous or all(r['topicId']==tid for r in previous),'NUMBER CONFLICT'
 state=sys.argv[1]; reason=sys.argv[2]
 e=dict(topicId=tid,projectId='adc-023',name='异步强化学习轨迹训练引擎',projectPath=str(A.parent.parent/'adc-023'),domain='AI Infra 与底层算法',subdirections=['分布式训练数值一致性与训练状态弹性迁移'],stack='Python 3.9+ 标准库 CPU真实多进程',purpose='采样进程按行为策略生成有记忆轨迹，学习器以滞后轨迹构造离策略训练目标并发布新策略',inputs=['轨迹身份、时间位置、观测、动作、奖励和行为对数概率','片段起始隐藏状态、行为版本和终止/截断标志','学习器参数、优化器及发布版本'],outputs=['逐转移离策略目标及损失梯度','训练参数与动量更新','可供采样端使用的策略快照和轨迹接纳状态'],workflow=['策略领取','随机过程采样','轨迹片段封装','有界跨进程交接','递归状态重放','离策略目标构造','梯度更新','策略版本发布'],capabilities=['行为采样与版本钉住','轨迹身份与组装','有界交接','终止与截断目标','重要性比值与迹校正','循环网络反向及动量更新','不可变策略发布'],contracts=['行为概率必须属于产生该动作的策略','隐藏状态对应片段开始之前','真正终止不引入后继价值，截断保留真实末观测','一次更新使用同一学习器策略快照','发布仅引用完整参数'],sources=['https://docs.ray.io/en/latest/rllib/algorithms.html',str(A/'capacity.md')],auditPath=str(A),relatedTopicIds=[],dedup={'sha256':sha(raw),'coveredThrough':len(rows),'closest':['adc-011-historical','adc-016-delayed-feedback-training-replay','adc-021-distributed-contrastive-training','adc-022-dp-training-execution-and-accounting'],'conclusion':'异步环境反馈由动作策略生成，离策略比值、轨迹时间边界与循环记忆共同决定目标；与可分样本积累、迟到标签回放、全局负样本或隐私裁剪的核心训练语义不同。历史题面库完整字节解析，模型语义复核覆盖受输出限制，保留待核项。'},seq=len(rows)+1,revision=rev.get(tid,0)+1,status=state,reason=reason,updatedAt=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat())
 shutil.copy2(P,A/('project_topics.before.%s.txt'%state)); out=raw+(json.dumps(e,ensure_ascii=False)+'\n').encode();tmp=P.with_suffix('.txt.adc023.tmp');tmp.write_bytes(out);os.replace(tmp,P)
 assert P.read_bytes().startswith(raw)
 result={'beforeSha256':sha(raw),'afterSha256':sha(out),'events':len(rows)+1,'projects':len(set(r['topicId'] for r in rows)|{tid}),'event':e}
 (A/('registration.%s.json'%state)).write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='event'}))
finally:os.close(fd);lock.unlink()
