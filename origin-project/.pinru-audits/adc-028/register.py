import json,pathlib,hashlib,os,datetime,sys
p=pathlib.Path('/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt');lock=p.with_suffix('.txt.lock');fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
try:
 old=p.read_bytes();a=[json.loads(l) for l in old.decode().splitlines() if l and not l.startswith('#')];r={}
 for i,x in enumerate(a):
  assert x['seq']==i+1 and x['revision']==r.get(x['topicId'],0)+1;r[x['topicId']]=x['revision']
 mine=[x for x in a if x['projectId']=='adc-028'];topic='adc-028-filtered-exact-vector-kernel'
 if mine:x=mine[-1].copy();assert x['topicId']==topic
 else:x=dict(topicId=topic,projectId='adc-028',name='带过滤条件与动态更新的精确向量检索内核',projectPath='/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-028',domain='AI Infra 与底层算法',subdirections=['C/C++/Rust 极限性能优化'],stack='C++20/Apple clang21 ARM64 CPU',purpose='持续增删向量集的属性过滤精确Top-K，统一版本可见性、并列和旧块生命周期',inputs=['稳定ID和FP32向量','属性、增删事件','查询向量、过滤和K'],outputs=['指定快照的精确有序近邻','版本及生命周期统计'],workflow=['身份接纳','块持有','过滤资格','距离计算','候选扫描','Top-K归并','发布快照及旧块释放'],capabilities=['版本身份','不可变向量块','属性倒排','FP64距离核','候选扫描','确定Top-K','快照回收'],contracts=['过滤与向量同版本','在途删除不悬空','等距按ID递增','不退化为近似搜索'],sources=['https://github.com/facebookresearch/faiss/wiki/Setting-search-parameters-for-one-query'],auditPath=str(pathlib.Path(__file__).parent),relatedTopicIds=[],dedup={'sha256':hashlib.sha256(old).hexdigest(),'coveredThrough':len(a),'closest':['adc-014-historical','adc-009-historical','adc-024-arrow-ipc-stream-decoding'],'conclusion':'整体用途不同：数组归约、队列模拟和列数组解码不计算动态属性集合的精确近邻；共享生命周期机制不等同整体题材。题目库完整解析1202条，语义近似记录另记，未认证全库逐字语义覆盖。'})
 x.update(seq=len(a)+1,revision=r.get(topic,0)+1,status=sys.argv[1],reason=sys.argv[2],updatedAt=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat())
 p.with_name(p.name+'.adc028.backup.'+str(len(a))).write_bytes(old);new=old+ (json.dumps(x,ensure_ascii=False)+'\n').encode();tmp=p.with_name(p.name+'.adc028.tmp');tmp.write_bytes(new);tmp.replace(p);assert p.read_bytes().startswith(old)
 report={'before':hashlib.sha256(old).hexdigest(),'after':hashlib.sha256(new).hexdigest(),'events':len(a)+1,'projects':len(r)+(not mine),'status':x['status'],'topicId':topic}
 pathlib.Path(__file__).with_name('registry-'+str(x['revision'])+'.json').write_text(json.dumps(report,indent=2));print(report)
finally:os.close(fd);lock.unlink()
