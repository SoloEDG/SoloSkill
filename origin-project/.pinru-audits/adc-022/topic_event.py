# coding: utf-8
"""Append one project-topic event with lock, backup and atomic replace."""
import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

BANK = Path('/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt')
AUDIT = Path(__file__).resolve().parent
STATUS = sys.argv[1]
EXPECTED = sys.argv[2] if len(sys.argv) > 2 else None

REASONS = {
    'reserved': '全库31事件21身份语义核对后预留；工程尚未创建，Opacus替代评估与12槽位仍待验证',
    'building': '预留成功后开始创建工程文件',
    'baseline_ready': '冻结快照项目级构建/单测/多进程/基准验证完成；逐题P5/P6仍未完成',
    'qualified': '12题逐题P5/P6与独立复核全部通过',
    'blocked': '环境或容量阻碍，保留现场',
    'abandoned': '取消或换题材，保留历史',
}

BASE = {
    'topicId': 'adc-022-dp-training-execution-and-accounting',
    'projectId': 'adc-022',
    'name': '可审计差分隐私训练执行台',
    'projectPath': '/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-022',
    'domain': 'AI Infra 与底层算法',
    'subdirections': ['分布式训练数值一致性与训练状态弹性迁移'],
    'stack': 'Python 3.9.6 + NumPy 2.0.2，标准库 unittest 与 multiprocessing spawn；macOS ARM64 CPU；实测状态待记录',
    'purpose': '把按包含概率的随机抽样、逐样本梯度、跨参数裁剪、噪声注入、优化器提交与隐私消耗账本组成同一可审计链路，并保证物理微批、进程分片、重试和拓扑变化下同一逻辑步等价',
    'inputs': ['记录集与每逻辑步包含概率/批大小', '裁剪范数、噪声乘子、目标delta与采样率计划', '进程/参数分片布局、重试与中断事件', '旧版检查点'],
    'outputs': ['裁剪并加噪的参数更新及逐样本贡献', '可复核的epsilon/delta账本与噪声校准结果', '可跨进程数恢复的训练状态与检查点'],
    'workflow': ['抽样计划与样本身份', '逐样本梯度与跨参数范数', '裁剪贡献累积', '跨进程贡献幂等汇合', '噪声注入与优化器事务提交', '隐私消耗入账与sigma校准', '检查点与弹性迁移'],
    'capabilities': ['Poisson抽样与逻辑步身份', '逐样本梯度与共享参数净范数', '物理微批累积', '跨进程贡献汇合与围栏', '可控噪声随机状态', '事务式优化器提交', 'RDP隐私记账与校准', '弹性检查点'],
    'contracts': ['同一逻辑步在物理切分/进程数/重试/恢复下更新等价', '噪声尺度与裁剪范数、发布量敏感度同一口径', '只有已提交步进入账本且每次仅一次', '失败步不改变模型、动量、噪声流和账本', '共享参数的净贡献只计一次', '恢复后的样本身份不重不漏'],
    'sources': ['https://opacus.ai/tutorials/intro_to_advanced_features', 'https://arxiv.org/abs/1607.00133', 'https://arxiv.org/abs/1908.10530', str(AUDIT / 'capacity.md')],
    'auditPath': str(AUDIT),
    'relatedTopicIds': [],
}

lock = BANK.with_suffix('.lock')
fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
try:
    old = BANK.read_bytes()
    rows = [json.loads(l) for l in old.decode().splitlines() if l.strip() and not l.startswith('#')]
    if EXPECTED and hashlib.sha256(old).hexdigest() != EXPECTED:
        raise SystemExit('bank hash changed since dedup')
    rev = {}
    for i, rec in enumerate(rows, 1):
        assert rec['seq'] == i, (rec['seq'], i)
        rev[rec['topicId']] = rev.get(rec['topicId'], 0) + 1
        assert rev[rec['topicId']] == rec['revision'], rec
    prev = [r for r in rows if r['topicId'] == BASE['topicId']]
    rec = dict(prev[-1]) if prev else dict(BASE)
    rec['dedup'] = {
        'sha256': hashlib.sha256(old).hexdigest(),
        'coveredThrough': len(rows),
        'closest': ['adc-007-pipeline-training', 'adc-011-variable-length-gradient-accumulation', 'adc-020-competing-risk-survival-learning'],
        'conclusion': '整体用途是带噪声/敏感度/隐私账本的可审计DP训练链路及重试/拓扑一致性，不是流水线微批、变长计权或生存似然；仅共享训练子方向，不构成替换名词可覆盖的重复。Opacus直接满足度待实测。',
    }
    if prev and prev[-1]['status'] == STATUS:
        raise SystemExit('idempotent')
    rec.update(
        seq=len(rows) + 1,
        revision=len(prev) + 1,
        status=STATUS,
        reason=REASONS.get(STATUS, STATUS),
        updatedAt=datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(),
    )
    new = old + (json.dumps(rec, ensure_ascii=False) + '\n').encode()
    backup = BANK.parent / 'backups' / ('adc022-before-%d.txt' % rec['seq'])
    backup.parent.mkdir(exist_ok=True)
    backup.write_bytes(old)
    tmp = BANK.with_suffix('.tmp')
    tmp.write_bytes(new)
    os.replace(tmp, BANK)
    assert BANK.read_bytes().startswith(old)
    ids = {r['topicId'] for r in rows + [rec]}
    out = {
        'before': hashlib.sha256(old).hexdigest(),
        'after': hashlib.sha256(new).hexdigest(),
        'projects': len(ids),
        'events': len(rows) + 1,
        'event': rec,
    }
    (AUDIT / ('topic-' + STATUS + '.json')).write_text(json.dumps(out, ensure_ascii=False, indent=2))
    print(json.dumps({k: out[k] for k in ('before', 'after', 'projects', 'events')}, ensure_ascii=False))
finally:
    os.close(fd)
    lock.unlink()
