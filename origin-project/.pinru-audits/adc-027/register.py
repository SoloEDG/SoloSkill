# coding: utf-8
import json,pathlib,os,hashlib,shutil,datetime,sys
A=pathlib.Path(__file__).parent;P=pathlib.Path('/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt');lock=P.with_suffix('.txt.lock');fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
try:
 raw=P.read_bytes();r=[json.loads(l) for l in raw.decode().splitlines() if l and not l.startswith('#')];rev={}
 for i,x in enumerate(r,1):
  assert x['seq']==i;rev[x['topicId']]=rev.get(x['topicId'],0)+1;assert x['revision']==rev[x['topicId']]
 tid='adc-027-native-view-autograd';assert all(x['topicId']==tid for x in r if x['projectId']=='adc-027')
 e=dict(seq=len(r)+1,topicId=tid,revision=rev.get(tid,0)+1,projectId='adc-027',name='支持张量视图与重计算的原生自动微分引擎',projectPath=str(A.parent.parent/'adc-027'),domain='AI Infra 与底层算法',subdirections=['C/C++/Rust 极限性能优化'],stack='C++17 CPU double，Autograd1.8独立参照',purpose='执行有限向量算子并记录动态反向图，为共享存储视图和重复反向提供梯度及激活重计算',inputs=['浮点叶子与共享存储视图','add/mul/tanh/sum动态图','反向种子、保留图及丢弃激活请求'],outputs=['前向向量/标量','共享叶子累积梯度','激活存储峰值与版本错误'],workflow=['存储与视图','原生前向','图记录','保存版本','反向调度','叶子汇合','重计算与释放'],capabilities=['shared_ptr存储所有权','步长视图','有限算子核','拓扑记录与版本前置检查','逆拓扑反向','叶子累积','可丢弃tanh激活重建'],contracts=['视图别名写入共享版本','保存值修改后反向拒绝','重复保留反向累积叶子梯度','已消费图拒绝再次反向','存储释放按实际共享所有权'],status=sys.argv[1],reason=sys.argv[2],updatedAt=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),sources=['https://docs.pytorch.org/docs/2.15/notes/autograd.html'],auditPath=str(A),relatedTopicIds=[],dedup={'sha256':hashlib.sha256(raw).hexdigest(),'coveredThrough':len(r),'closest':['adc-011-historical','adc-013-historical','adc-023-asynchronous-recurrent-trajectory-training'],'conclusion':'旧项目为固定训练或权重内核；本项目为运行期动态求导图、共享存储版本及激活重建，核心输入输出不同。完整题目语义复核限制另记。'})
 shutil.copy2(P,A/('topics-before-'+sys.argv[1]+'.txt'));out=raw+(json.dumps(e,ensure_ascii=False)+'\n').encode();tmp=P.with_suffix('.adc024.tmp');tmp.write_bytes(out);os.replace(tmp,P);assert P.read_bytes().startswith(raw)
 (A/('registration-'+sys.argv[1]+'.json')).write_text(json.dumps({'event':e,'beforeSha256':hashlib.sha256(raw).hexdigest(),'afterSha256':hashlib.sha256(out).hexdigest(),'events':len(r)+1,'projects':len(set(x['topicId'] for x in r)|{tid})},ensure_ascii=False,indent=2));print(e['status'],len(r)+1)
finally:os.close(fd);lock.unlink()
