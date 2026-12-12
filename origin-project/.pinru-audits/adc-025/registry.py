# coding: utf-8
from pathlib import Path
import json,hashlib,os,sys
from datetime import datetime
from zoneinfo import ZoneInfo
A=Path(__file__).resolve().parent;B=Path('/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt');T='adc-025-xml-stream-selection'
def update(status,reason):
 lock=Path(str(B)+'.lock');fd=os.open(lock,os.O_EXCL|os.O_CREAT|os.O_WRONLY,0o600)
 try:
  old=B.read_bytes();rows=[json.loads(s) for s in old.decode().splitlines() if s and not s.startswith('#')];assert [r['seq'] for r in rows]==list(range(1,len(rows)+1))
  own=[r for r in rows if r['topicId']==T];assert all(r['topicId']==T for r in rows if r['projectId']=='adc-025')
  if own:r=dict(own[-1])
  else:
   r=dict(topicId=T,projectId='adc-025',name='XML流式选择与子树提取引擎',projectPath=str(A.parents[1]/'adc-025'),domain='AI Infra 与底层算法',subdirections=['流式 Parser 任意切分状态机'],stack='Python3.9+标准库Expat/SAX；CPU真实字节流，待实测',
    purpose='从任意切分XML按限定查询子集增量选择节点，保持命名空间、子树语义、文档顺序和确认边界',
    inputs=['UTF-8/UTF-16 XML字节块','固定查询与静态前缀绑定'],outputs=['带展开名的节点身份','可独立解析的子树结果','局部闭合与整文档确认状态及结构化失败'],
    workflow=['增量词法及XML结构事件','命名空间入栈与重绑定','结构及展开属性校验','查询静态编译','增量路径匹配','选中子树保留','按开始顺序发布及文档结束确认'],
    capabilities=['受限XML词法安全边界','命名空间作用域','结构帧及属性检查','限定路径编译','祖先/子级增量匹配','子树序列化保留','有序确认队列'],
    contracts=['查询前缀按静态上下文解析，不随输入重绑定','默认命名空间不适用于无前缀属性','分块不改变结果及终态','局部结果不冒充整文档有效','DTD及外部资源明确拒绝'],
    sources=['https://www.w3.org/TR/xml-names/','https://www.w3.org/TR/xpath-31/',str(A/'capacity.md')],auditPath=str(A),relatedTopicIds=[],
    dedup=dict(sha256=hashlib.sha256(old).hexdigest(),coveredThrough=len(rows),closest=['adc-012-historical','adc-024-arrow-ipc-stream-decoding'],conclusion='通道消息/Arrow列数组发布不包含XML展开名作用域、祖先匹配与子树闭合；其余训练/数值工程整体目的不同。项目无编号冲突；逐题历史核心目标仍需复核，格式交付不等于资格。'))
  if status=='baseline_ready':r['stack']='Python3.9.6/macOS ARM64标准库Expat/SAX已实测；Python3.12.16/Linux隔离试跑'
  r.update(seq=len(rows)+1,revision=len(own)+1,status=status,reason=reason,updatedAt=datetime.now(ZoneInfo('Asia/Shanghai')).isoformat())
  new=old+json.dumps(r,ensure_ascii=False).encode()+b'\n';(B.parent/'backups'/('adc025-before-%d.txt'%r['seq'])).write_bytes(old);tmp=Path(str(B)+'.adc025.tmp');tmp.write_bytes(new);os.replace(tmp,B);assert B.read_bytes().startswith(old)
  e=dict(seq=r['seq'],revision=r['revision'],status=status,before=hashlib.sha256(old).hexdigest(),after=hashlib.sha256(new).hexdigest(),events=len(rows)+1,projects=len({x['topicId'] for x in rows}|{T}))
  with (A/'registry-events.jsonl').open('a') as f:f.write(json.dumps(e)+'\n')
  print(json.dumps(e))
 finally:os.close(fd);lock.unlink()
if __name__=='__main__':update(sys.argv[1],sys.argv[2])
