import hashlib
import json
from pathlib import Path
import re

audit = Path(__file__).resolve().parent
bank = Path("/Users/cool/.codex/visualizations/2026/11/27/01a21d4b-86ba-73a0-b1c4-477d380ae305/prompt_excerpt.txt")
snapshot = Path("/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/platform-20261209-10/reviewed-prompts.txt")
live = audit/"platform-live.json"
drafts = sorted((audit.parent/"adc-016/p5-revision/drafts").glob("*.txt"))
status = audit.parent/"adc-016/p5-revision/status.md"
numbered = re.findall(r"(?ms)^(\d+)\. (.*?)(?=^\d+\. |\Z)", bank.read_text())
assert all(int(i) == j for j, (i, _) in enumerate(numbered,1))
records = json.loads(live.read_bytes())
all_live = [(str(v["id"]),v.get("prompt_excerpt") or "") for page in records["pages"] for v in page]
full_live = [(str(v["id"]),v.get("user_prompt") or "") for v in records["details"]]
probes = {
    "gen-02":r"游程|连续重复|复用帧|重复帧|重复段|压缩段|相同特征|CTC|隐路径|逻辑帧|固定特征",
    "feature-06":r"回绕|计数器|本地时钟|采集时钟|时窗|水位线|模时钟|采样频率|固定采样|锚点.*时间|时间.*锚点|(?:可能|可行)解释",
    "feature-03":r"修订|版本.*样本|锚点|重叠.*剪|拼接.*定位|拼接.*剪",
}
targets = {
    "txt_all": numbered,
    "platform_all_excerpt": all_live,
    "platform_selected_full": full_live,
    "positive_negative_snapshot":re.findall(r"(?ms)^# (\d+) (.*?)(?=^# \d+ |\Z)",snapshot.read_text()),
    "adc016_recent": [(p.name,p.read_text()) for p in drafts] + [("status.md", status.read_text())],
}
report = {}
for name,rows in targets.items():
    report[name] = dict(count=len(rows), hits={
        case: [{"id":case_id,"matches":sorted(set(m.group(0) for m in re.finditer(pat,t,re.I)))}
               for case_id,t in rows if re.search(pat,t,re.I)]
        for case,pat in probes.items()})
report["hashes"] = {p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in (bank,snapshot,live,*drafts,status)}
report["scope"] = records["status"]
print(json.dumps(report,indent=2,ensure_ascii=False))
