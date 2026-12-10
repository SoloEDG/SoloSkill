"""Read all visible records from every historical snapshot and index semantic neighbors."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

BANK = Path("/Users/cool/.codex/visualizations/2026/11/27/01a21d4b-86ba-73a0-b1c4-477d380ae305/prompt_excerpt.txt")
REVIEWED = Path("/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/platform-20261209-10/reviewed-prompts.txt")
AUDIT = Path(__file__).resolve().parent
terms = {
    "latent_path": r"后验|路径边际|路径概率|非逐帧|潜在对齐|对齐.{0,3}概率|单调路径|CTC|权重路径",
    "burst": r"空白.{0,8}(间隙|连续|游程)|持续.{0,6}空白|游程|成团|突发|尾风险|尾部风险",
    "paired_onset": r"联合.{0,7}(事件|概率|置信)|同一条路径|发声|窗口.{0,7}(同时|互斥)|开始帧|出现.{0,4}起点|条件概率",
    "duration": r"截尾|右删失|区间删失|持续长度|持续时长|重复.{0,5}(字符|符号)|观察.*时长",
    "related_aggregate": r"直方图|分位值范围|校准|截止.{0,5}反馈|延迟标签",
}


def sha(contents):
    return hashlib.sha256(contents).hexdigest()


def index(texts):
    matches = {name: [] for name in terms}
    for key, value in texts:
        for name, pattern in terms.items():
            if re.search(pattern, value, re.I):
                matches[name].append(key)
    return matches


def main():
    contents = BANK.read_bytes()
    text = contents.decode()
    entries = [(int(m[1]), m[2]) for m in re.finditer(r"(?m)^(\d+)\.\s(.+)$", text)]
    assert [i for i, _ in entries] == list(range(1, len(entries) + 1))
    status = Counter(re.findall(r"(?m)^# BEGIN PROJECT .*?status=([^ ]+)", text))
    local = {"sha256": sha(contents), "count": len(entries), "project_block_status": status,
             "matches": index(entries)}

    contents = (AUDIT / "platform-live.json").read_bytes()
    platform = json.loads(contents)
    summaries = {item["id"]: item for page in platform["pages"] for item in page}
    assert len(summaries) == platform["status"]["total"]
    details = platform["details"]
    live = [(item["id"], item.get("user_prompt") or "") for item in details]
    live_result = {"sha256": sha(contents), "pages": len(platform["pages"]), "details": len(details),
                   "summaries": len(summaries), "errors": platform["errors"],
                   "summary_matches": index((key, item.get("prompt_excerpt") or "")
                                            for key, item in summaries.items()),
                   "statuses": Counter(str(item["status"]) for item in details),
                   "matches": index(live), "missing_visible_prompt": [i for i, prompt in live if not prompt]}

    reviewed = REVIEWED.read_bytes()
    reviewed_records = json.loads(REVIEWED.with_name("reviewed-records.json").read_bytes())
    reviewed_result = {
        "sha256": sha(reviewed), "bytes": len(reviewed), "count": len(reviewed_records),
        "matches": index((item["id"], item["user_prompt"]) for item in reviewed_records),
    }
    print(json.dumps({"local": local, "live": live_result, "reviewed": reviewed_result},
                     ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
