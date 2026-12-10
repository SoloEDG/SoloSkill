"""Append validated adc-017 project-topic lifecycle records."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from datetime import datetime
from zoneinfo import ZoneInfo

bank=Path("/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt")
audit=Path("/Users/cool/work/self-project/solo/SoloSkill/origin-project/.pinru-audits/adc-017")
project=Path("/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-017")
topic="adc-017-monotone-alignment-training"
domain="AI Infra 与底层算法"
directions=["分布式训练数值一致性与训练状态弹性迁移","流式 Parser 任意切分状态机",
            "C/C++/Rust 极限性能优化","无提示统计不变量排障"]
keys=set("seq topicId revision projectId name projectPath domain subdirections stack purpose inputs outputs workflow capabilities contracts status reason updatedAt sources auditPath relatedTopicIds dedup".split())

def read(raw):
    rows=[json.loads(line) for line in raw.decode().splitlines() if line.strip() and not line.startswith("#")]
    revisions={}
    for index,row in enumerate(rows,1):
        assert keys <= row.keys() and row["seq"]==index and row["domain"]==domain
        ident=row["topicId"]
        assert row["revision"]==revisions.get(ident,0)+1
        revisions[ident]=row["revision"]
    return rows

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

status,expected,reason=sys.argv[1:4]
lock=bank.with_suffix(".txt.lock")
fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
os.close(fd)
try:
    prior=bank.read_bytes()
    assert digest(prior)==expected,"题材库发生变化，补查后再登记"
    rows=read(prior)
    previous=[row for row in rows if row["topicId"]==topic]
    if previous:
        row=previous[-1].copy()
        assert row["status"]!=status
        if status=="baseline_ready":
            row["stack"]="Python 3.9.6 标准库及 Apple Clang 21/C++20，macOS ARM64 原生实测"
            row["sources"]=[*row["sources"],str(audit/"baseline.log"),str(audit/"manifest.json")]
    else:
        assert status=="reserved" and not project.exists()
        row=dict(topicId=topic,projectId="adc-017",name="变长符号序列对齐训练台",projectPath=str(project),
                 domain=domain,subdirections=directions,stack="计划 Python 标准库及 C++20，本机 ARM64",
                 purpose="以未逐帧标注的变长特征训练离散序列对齐模型，并诊断路径质量",
                 inputs=["逐帧变长特征","按样本给定的目标符号序列","模型参数和可选样本权重"],
                 outputs=["单调路径边际概率、后验、梯度","可对照的训练状态","路径统计诊断"],
                 workflow=["增量接纳完整样本","特征投影到帧得分","单调路径前后传播","训练汇合与诊断"],
                 capabilities=["严格训练记录解析","原生 CTC 数值核","分片梯度汇合","路径后验诊断"],
                 contracts=["允许空符号分隔重复目标","目标没有可行路径时显式不可用","已确认训练步骤的状态与口径绑定"],
                 sources=[str(audit/"capacity.md"),"https://www.cs.utoronto.ca/~graves/icml_2006.pdf"],
                 auditPath=str(audit),relatedTopicIds=[],dedup=dict(sha256=expected,coveredThrough=len(rows),
                   closest=["adc-011-historical","adc-012-historical","adc-016-delayed-feedback-training-replay"],
                   conclusion="潜在路径的对齐边际、后验和梯度，与掩码计权、通道消息、快照特征连接都不同"))
    row.update(seq=len(rows)+1,revision=len(previous)+1,status=status,reason=reason,
               updatedAt=datetime.now(ZoneInfo("Asia/Shanghai")).isoformat())
    following=prior+(b"" if not prior or prior.endswith(b"\n") else b"\n")+(json.dumps(row,ensure_ascii=False)+"\n").encode()
    assert read(following)==[*rows,row]
    (audit/f"project_topics.before-{status}.txt").write_bytes(prior)
    with tempfile.NamedTemporaryFile(dir=bank.parent,delete=False) as handle:
        temp=Path(handle.name)
        try:
            handle.write(following)
            handle.flush()
            os.fsync(handle.fileno())
            temp.chmod(bank.stat().st_mode & 0o777)
            os.replace(temp,bank)
        finally:
            if temp.exists(): temp.unlink()
    verified=bank.read_bytes()
    assert verified==following and verified.startswith(prior) and read(verified)[-1]==row
    print(json.dumps(dict(topicId=topic,status=status,revision=row["revision"],shaBefore=digest(prior),
       shaAfter=digest(verified),events=len(rows)+1,projects=len({x["topicId"] for x in [*rows,row]}),
       prefixUnchanged=True),ensure_ascii=False))
finally:
    lock.unlink()
