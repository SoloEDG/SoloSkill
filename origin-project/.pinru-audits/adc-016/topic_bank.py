import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

bank = Path("/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt")
audit = Path("/Users/cool/work/self-project/solo/SoloSkill/origin-project/.pinru-audits/adc-016")
origin = Path("/Users/cool/work/self-project/solo/SoloSkill/origin-project")
domain = "AI Infra 与底层算法"
sub = ["分布式训练数值一致性与训练状态弹性迁移", "流式 Parser 任意切分状态机", "C/C++/Rust 极限性能优化", "无提示统计不变量排障"]
historical = [
    ("推测解码实验台", [0], "比较验证前草稿与分页缓存", ["接受位置","草稿 token"], ["提交前缀","缓存页轨迹"], ["草稿→验证→提交"], ["拒绝、回滚和页面统计"], ["拒绝后动作与提交位置对应"]),
    ("流水线训练实验台", [0], "检查微批阶段训练正确性", ["微批和阶段放置"], ["阶段轨迹和更新参数"], ["前反向交错→同步更新"], ["分段计算、在途激活"], ["同一步版本、全批一致"]),
    ("GEMM 融合台", [2], "比较线性层融合 epilogue", ["FP32 矩阵与 bias"], ["ReLU 输出、耗时"], ["乘法→bias→ReLU"], ["C++/Metal、独立双精度参考"], ["融合对照"]),
    ("原生工作窃取任务图", [2], "测定并发任务调度", ["任务依赖图、worker"], ["任务结果与并发指标"], ["本地推送→窃取→任务执行"], ["有界队列、串行参照"], ["独立任务依赖和唯一执行"]),
    ("专家路由实验台", [2], "验证 MoE 路由执行与回填", ["Token、专家矩阵、候选"], ["专家选择与模型输出"], ["分配专家→执行→回填"], ["原生 NumPy 前向，顺序和分组"], ["输出原 Token 次序"]),
    ("变长序列梯度积累", [0], "变长序列微批计权和持久贡献", ["padding、微批、贡献"], ["损失分母和更新参数"], ["有效位置计算→微批累计→提交"], ["SQLite 持久提交、重复接纳"], ["完整批次等价"]),
    ("多路复用帧解析", [1], "交错字节流独立输送消息", ["通道标志、载荷、代次和顺序"], ["完整消息和待确认状态"], ["帧解析→通道组装→消费确认"], ["取消、开启、快照"], ["任意分块，通道隔离"]),
    ("低比特权重解包", [2], "打包权重线性层原生消费", ["2–8 位分组权重、缩放、输入"], ["解包值和推理结果"], ["位读取→组缩放→线性层"], ["标量与 NEON 对照"], ["逐值一致和未对齐视图"]),
    ("SIMD 尾部优化", [2], "尾部掩码读取和有限值归约", ["浮点数组、对齐和尾长"], ["归约值、错误和耗时"], ["主循环→尾部→累加"], ["守卫页、并行合并"], ["访存范围和容差"]),
    ("分布式延迟直方图", [3], "诊断节点窗口观测异常", ["累计桶、窗口修订、请求级证据"], ["总览、差异和修正验证"], ["窗口接纳→聚合→对照"], ["分层缩小异常、复算"], ["累计桶和总数一致"]),
]
fields = {"seq","topicId","revision","projectId","name","projectPath","domain","subdirections","stack","purpose","inputs","outputs","workflow","capabilities","contracts","status","reason","updatedAt","sources","auditPath","relatedTopicIds","dedup"}
def parse(data):
    records = []
    revisions = {}
    for line in data.decode().splitlines():
        if not line or line.startswith("#"):
            continue
        row = json.loads(line)
        topic = row["topicId"]
        assert fields <= row.keys()
        assert row["seq"] == len(records) + 1
        assert row["revision"] == revisions.get(topic,0) + 1
        assert row["domain"] == domain
        revisions[topic] = row["revision"]
        records.append(row)
    return records

def sha(data):
    return hashlib.sha256(data).hexdigest()

action = sys.argv[1]
expected_hash = sys.argv[2]
lock = bank.with_suffix(bank.suffix + ".lock")
fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
try:
    os.close(fd)
    before = bank.read_bytes()
    assert sha(before) == expected_hash, "题材库变化，继续前补做差异排重"
    records = parse(before)
    def append(topic, status, reason, **payload):
        row = {"seq":len(records)+1,"topicId":topic,"revision":1+sum(x["topicId"]==topic for x in records),
               "status":status,"reason":reason,"updatedAt":datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(),
               "domain":domain, **payload}
        records.append(row)
        new.append(row)
    new = []
    topic = "adc-016-delayed-feedback-training-replay"
    if action == "reserved":
        assert not records
        for i,(name,dirs,purpose,inputs,outputs,workflow,capabilities,contracts) in enumerate(historical,6):
            pid = f"adc-{i:03}"
            project = origin / pid
            readme = project / "README.md"
            assert readme.is_file()
            append(f"{pid}-historical", "building", "历史已建工程补录。本轮读取 README；未独立复跑旧基线验证或确认整套合格。",
                   projectId=pid,name=name,projectPath=str(project),subdirections=[sub[j] for j in dirs],
                   stack="历史说明见 README；本轮未复测",purpose=purpose,inputs=inputs,outputs=outputs,
                   workflow=workflow,capabilities=capabilities,contracts=contracts,
                   sources=[str(readme)],auditPath=str(origin/".pinru-audits"/pid),relatedTopicIds=[],
                   dedup={"sha256":expected_hash,"coveredThrough":0,"conclusion":"历史补录不追溯新颖性认证"})
        assert not (origin/"adc-016").exists()
        reviewed = before + b"".join((json.dumps(row,ensure_ascii=False)+"\n").encode() for row in new)
        append(topic,"reserved","通过当前可核实项目题材的语义核查，预留后创建",
               projectId="adc-016",name="延迟标签训练回放台",projectPath=str(origin/"adc-016"),subdirections=sub,
               stack="计划 Python 3.9 / C++20 / Make，ARM64 本机 CPU",
               purpose="离线复放带迟到特征与反馈的预测日志，构造可比训练及评估样本",
               inputs=["逐行预测、特征发布与标签到达事件","事件业务时间、获知时间、实体和样本标识"],
               outputs=["按时点关联的训练行","稀疏模型更新","按反馈观察截止的模型质量"],
               workflow=["原始字节→事件","时点关联和标签过滤","稀疏训练和统计评估"],
               capabilities=["增量记录接纳","原生特征查询和候选排序","稀疏训练","概率误差评估"],
               contracts=["特征和标签来源可核对","稳定样本身份","数值对照与切分等价"],
               sources=[str(audit/"capacity.md"),str(audit/"history-scan.json")],auditPath=str(audit),
               relatedTopicIds=[],
               dedup={"sha256":sha(reviewed),"coveredThrough":10,"closest":["adc-011-historical","adc-012-historical","adc-015-historical"],"conclusion":"历史分别处理梯度贡献、通道帧、延迟桶；没有以曝光为中心的时点关联+延迟标签训练评估工作流；adc-001~005 仅 TXT 历史覆盖"})
    else:
        previous = next(x for x in reversed(records) if x["topicId"]==topic)
        assert previous["status"] != action
        payload = {k:v for k,v in previous.items() if k not in {"seq","topicId","revision","status","reason","updatedAt","domain"}}
        if action == "baseline_ready":
            payload["stack"] = "Python 3.9.6 / C++20 / GNU Make / Apple Clang 21 / macOS ARM64，已实测"
            payload["sources"] = payload["sources"] + [str(audit/"baseline.log"),str(audit/"manifest.json")]
        append(topic,action,sys.argv[3],**payload)
    after = before + b"".join((json.dumps(row,ensure_ascii=False)+"\n").encode() for row in new)
    assert parse(after) == records
    backup = audit / f"project_topics.before-{action}.txt"
    with backup.open("xb") as handle:
        handle.write(before)
    with tempfile.NamedTemporaryFile(dir=bank.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(after)
            handle.flush()
            os.fsync(handle.fileno())
            temp.chmod(bank.stat().st_mode & 0o777)
            os.replace(temp,bank)
        finally:
            if temp.exists():
                temp.unlink()
    assert bank.read_bytes() == after
    verified = parse(bank.read_bytes())
    print(json.dumps({"mode":action,"before":sha(before),"after":sha(after),"projects":len({x["topicId"] for x in verified}),"events":len(verified),"appended":[{"topicId":r["topicId"],"revision":r["revision"],"seq":r["seq"],"status":r["status"]} for r in new],"prefixVerified":True},ensure_ascii=False))
finally:
    lock.unlink()
