# coding: utf-8
import hashlib, json, re
from pathlib import Path

ROOT = Path('/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-022')
AUD = Path(__file__).parent
DOC = ROOT / 'adc-022_提示词_1211.md'
text = DOC.read_text()

sections = {}
cur = None
for line in text.splitlines():
    m = re.match(r'^\*\*(.+)\*\*$', line.strip())
    if m:
        cur = m.group(1); sections[cur] = []; continue
    m = re.match(r'^(\d+)\. 【困难】(.+)$', line.strip())
    if m and cur:
        sections[cur].append(m.group(2))

ORDER = [
    ('development', '功能开发', '功能开发'),
    ('bugfix', 'Bugfix', 'Bugfix'),
    ('diagnosis', '问题排查与诊断', '问题排查与诊断'),
    ('migration', '依赖升级与迁移', '依赖升级与迁移'),
]
GOALS = [
    '逐记录独立包含的抽样计划、稳定身份与跨进程一致的集合',
    '共享参数模型的净梯度、整表一次裁剪与分片一致更新',
    '跨参数分片数恢复全训练状态并保持后续轨迹一致',
    '只对已提交逻辑步入账的可变包含率账本与恢复',
    '带重复/陈旧/缺片围栏的幂等跨进程贡献汇合',
    '由目标 ε、δ 与包含率计划反推最小噪声乘子',
    '4 个物理微批累积成一个逻辑步、单次噪声与单次入账',
    '权重矩阵与偏置列分组裁剪、分组噪声与组合敏感度',
    '失败步的模型/动量/噪声/账本原子提交',
    '噪声幅度、裁剪范数与发布更新量的敏感度口径统一',
    '定位并修复跨 epoch 重复噪声，保持重试/恢复/分片不变',
    '旧版检查点迁移、下界账本与坏文件原子拒绝',
]

tasks = []
per_category = {}
idx = 0
for prefix, section, platform in ORDER:
    for n, body in enumerate(sections[section], 1):
        tid = '%s-%02d' % (prefix, n)
        tasks.append({
            'id': tid,
            'category': section,
            'platformTaskType': platform,
            'subdirection': '分布式训练数值一致性与训练状态弹性迁移',
            'difficulty': '待验证',
            'goal': GOALS[idx],
            'promptQuote': body[:60] + '…',
            'promptSha256': hashlib.sha256(body.encode()).hexdigest(),
            'status': 'formatted_pending_qualification',
        })
        per_category[section] = per_category.get(section, 0) + 1
        idx += 1

snapshot = json.loads((AUD / 'snapshot.json').read_text())
record = {
    'schemaVersion': 1,
    'project': {
        'id': 'adc-022',
        'domain': 'AI Infra 与底层算法',
        'subdirection': '分布式训练数值一致性与训练状态弹性迁移',
        'stack': 'Python 3.9.6 + NumPy 2.0.2, unittest, multiprocessing spawn, macOS ARM64',
        'snapshotSha256': snapshot['snapshotSha256'],
        'baselineRevision': 'frozen-20261211',
        'capacityLog': str(AUD / 'capacity.md'),
    },
    'architecture': str(AUD / 'architecture.json'),
    'isolation': {
        'solverCopies': ['/tmp/adc022-p1', '/tmp/adc022-p2', '/tmp/adc022-p3', '/tmp/adc022-p4', '/tmp/adc022-p5'],
        'outsidePathAccess': 'pilot transcripts scanned for /Users/cool, .agents, .pinru-audits: 0 hits at 2026-12-11T17:40+08:00',
        'note': 'pilot copies contain only the 27 frozen source files + TASK.md; no audits, solutions or other task texts',
    },
    'checks': [
        {'id': 'compile-unittest', 'command': 'make check', 'status': 'pass', 'log': 'logs/check.log',
         'observed': '26 tests OK'},
        {'id': 'demo', 'command': 'make demo', 'status': 'pass', 'log': 'logs/demo.log',
         'observed': '8 steps, checkpoint audit step=8 epsilon=778.24'},
        {'id': 'benchmark', 'command': 'make bench', 'status': 'pass', 'log': 'logs/bench.log',
         'observed': 'step3_ms=14.21, grad_loop_ms=2.59, rdp_1000_steps_ms=1.16, ckpt 0.31/0.12 ms'},
        {'id': 'gap-probes', 'command': 'python3 probes/gaps.py; probes/gaps2.py; probes/feature_gaps.py', 'status': 'pass',
         'log': 'logs/gaps.log, logs/gaps2.log, logs/feature-gaps.log',
         'observed': 'chunk/worker/epoch/scale/resume/failure gaps reproduced; missing features absent'},
    ],
    'requestedCounts': {'功能开发': 8, 'Bugfix': 2, '问题排查与诊断': 1, '依赖升级与迁移': 1},
    'qualifiedCounts': {'功能开发': 0, 'Bugfix': 0, '问题排查与诊断': 0, '依赖升级与迁移': 0},
    'researchGoals': [],
    'formattedPrompt': {
        'path': str(DOC),
        'sha256': hashlib.sha256(DOC.read_bytes()).hexdigest(),
        'categories': per_category,
        'status': 'formatted_pending_qualification',
        'missing': ['逐题 P5 独立复核', '逐题 P6 完整实跑', '逐题预算/验收证据', '题目库归档'],
    },
    'tasks': tasks,
    'historicalTasks': [
        {
            'id': 'withdrawn-logical-step-weighting',
            'reason': '全库语义复核判定与历史 #1086/#1083 同目标（逐样本按实际样本数归一、批次不可整除的单/多进程对照），按规则撤下；隔离实跑轨迹仅保留为工作量证据，不计当前题量。',
            'p6Workload': {'effectiveCalls': 64, 'status': 'executed_but_task_withdrawn'},
        }
    ],
    'projectTopicBank': {
        'path': '/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt',
        'topicId': 'adc-022-dp-training-execution-and-accounting',
        'revision': 2,
        'status': 'building',
        'sha256': 'bc433b91f661fce7346f021b342685f9a5e6697b9815197352ea91b6385e99a6',
        'events': 33,
        'projects': 17,
        'dedup': '全库 31 事件/16 身份预检；最相近 adc-007/011/020；共享训练子方向不构成整体重复',
    },
    'promptBank': {
        'path': '/Users/cool/.codex/visualizations/2026/11/27/01a21d4b-86ba-73a0-b1c4-477d380ae305/prompt_excerpt.txt',
        'beforeSha256': '98419cb45f26a90c75ca9029ad21465d9b50c71bcfe645f929f5f9226f45e3db',
        'records': 1202,
        'semanticDedup': 'full read; B1 duplicate withdrawn; 8 similar-but-different, 3 new; other 11 candidates no duplicate',
        'archiveStatus': 'pending',
    },
    'review': {
        'author': 'lead (deepseek-flash)',
        'reviewer': 'review-a/review-b/review-c (independent subagents)',
        'independent': True,
        'verdict': 'pending',
        'report': '/tmp/review-a.md, /tmp/review-b.md, /tmp/review-c.md (pending)',
    },
    'pilotRecords': [
        {'task': 'development-01', 'copy': '/tmp/adc022-p2', 'session': '6fa3d0a0-21c6-4120-a5ff-19048c94ecc4',
         'p6': 'p6-f1.json', 'acceptance': 'accept_f1.py', 'status': 'running/pending'},
        {'task': 'development-03', 'copy': '/tmp/adc022-p3', 'status': 'running'},
        {'task': 'bugfix-01', 'copy': '/tmp/adc022-p4', 'status': 'running'},
        {'task': 'development-08', 'copy': '/tmp/adc022-p5', 'status': 'running'},
    ],
    'status': 'formatted_pending_qualification',
}
(AUD / 'acceptance.json').write_text(json.dumps(record, ensure_ascii=False, indent=2))
print(json.dumps({'tasks': len(tasks), 'categories': per_category, 'snapshot': record['project']['snapshotSha256'],
                  'promptSha256': record['formattedPrompt']['sha256']}, ensure_ascii=False, indent=2))
