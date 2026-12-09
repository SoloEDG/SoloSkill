#!/usr/bin/env python3
"""Scan every numbered TXT record, then expose nearest records for manual semantic review."""
import hashlib
import json
import pathlib
import re

bank = pathlib.Path('/Users/cool/.codex/visualizations/2026/11/27/01a21d4b-86ba-73a0-b1c4-477d380ae305/prompt_excerpt.txt')
data = bank.read_text()
records = []
project = None
for line in data.splitlines():
    if line.startswith('# BEGIN PROJECT '): project=line.split()[3]
    match=re.match(r'^(\d+)\.\s+(.+)$',line)
    if match: records.append({'number':int(match.group(1)),'project':project,'text':match.group(2)})
def grams(text):
    text=re.sub(r'[\s\W_]+','',text)
    return {text[i:i+2] for i in range(len(text)-1)}
goals={
    'G1':'依赖图任务执行 前置任务结果就绪 后继运行 串行拓扑输出 并行任务调度',
    'G9':'多个独立生产线程并行提交工作池 每项任务只执行一次 多生产者队列 窃取线程',
    'F2':'间歇突发 空闲窃取线程休眠 新任务到达可靠唤醒 CPU占用 唤醒延迟',
    'F4':'一次窃取领取连续一批任务 批量任务 完成恰好一次 吞吐',
}
results={}
for key,goal in goals.items():
    g=grams(goal); scored=[]
    for record in records:
        other=grams(record['text']); score=len(g&other)/(len(g|other) or 1)
        scored.append((score,record))
    scored.sort(key=lambda x:x[0],reverse=True)
    results[key]=[{'similarity':round(score,4),**record} for score,record in scored[:20]]
output={'bankPath':str(bank),'bankSha256':hashlib.sha256(bank.read_bytes()).hexdigest(),
        'numberedRecordsScanned':len(records),'minNumber':min(r['number'] for r in records),
        'maxNumber':max(r['number'] for r in records),'topMatches':results}
pathlib.Path(__file__).with_name('bank-scan.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
for key,items in results.items():
    print(key,[(x['number'],x['project'],x['similarity']) for x in items[:10]])
