"""Retire the 10+5 formatted attempt after independent P5 triage."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PENDING = {
    11: {"G1", "G3", "G4", "G5", "G7", "G9"},
    12: {"G1", "G3", "G4", "G8", "G10"},
    13: {"G6", "G7", "G8"},
    14: {"G3", "G4", "G10"},
    15: {"G2", "G4", "G8"},
}
REASONS = {
    11: "简单正确方案、目标未定义或同批重复；其余目标仍缺两条正确路线与同语义预算",
    12: "部分现象已由 epoch/确认身份处理，其余有简单方案、语义缺口或重复",
    13: "大部分目标只在局部解包或报告上扩展，H3 不成立；流式、版本、并行仍待真实执行证据",
    14: "大部分目标只有直接扩展或测试报告，部分当前现象不实；并行、窗口、版本仍待证",
    15: "直接统计、重复旧核心、现象前提不实；跨窗修订、时间、撤销事件仍待证",
}

for number, pending in PENDING.items():
    project = f"adc-{number:03d}"
    source = ROOT / project / f"{project}_提示词_1209.md"
    archive = HERE / "historical" / f"{project}_提示词_1209-p5-10plus5-attempt.md"
    assert source.exists() and not archive.exists(), project
    body = source.read_bytes()
    lines = body.decode().splitlines()
    category = None
    items = []
    for line in lines:
        if line == "**0-1代码生成**":
            category = "generation"
        elif line == "**Feature迭代**":
            category = "feature"
        elif re.match(r"^\d+\. 【困难】", line):
            ident = ("G" if category == "generation" else "F") + str(
                sum(item["category"] == category for item in items) + 1)
            items.append({"id": ident, "category": category,
                          "sha256": hashlib.sha256(line.encode()).hexdigest(),
                          "p5Triage": "pending" if ident in pending else "fail",
                          "reason": REASONS[number]})
    assert len(items) == 15 and len(pending) == sum(i["p5Triage"] == "pending" for i in items)
    archive.write_bytes(body)
    assert archive.read_bytes() == body
    source.unlink()
    review = {"project": project, "reviewType": "independent_read_only_initial_P5_triage",
              "sourcePromptSha256": hashlib.sha256(body).hexdigest(),
              "historicalPrompt": str(archive),
              "result": {"fail": 15 - len(pending), "pending": len(pending), "pass": 0},
              "notFinalQualification": "No per-task sourced budget, full H1/H2/H3 evidence or P6 trajectory",
              "items": items}
    (HERE / f"{project}-p5-10plus5-triage.json").write_text(
        json.dumps(review, ensure_ascii=False, indent=2) + "\n")
    acceptance_path = ROOT / ".pinru-audits" / project / "acceptance.json"
    acceptance = json.loads(acceptance_path.read_text())
    acceptance.setdefault("historicalAttempts", []).append({
        "prompt": str(archive), "sha256": review["sourcePromptSha256"],
        "counts": {"generation": 10, "feature": 5, "bug": 0},
        "p5Triage": str(HERE / f"{project}-p5-10plus5-triage.json"),
        "status": "retired_after_p5_triage"})
    acceptance_path.write_text(json.dumps(acceptance, ensure_ascii=False, indent=2) + "\n")
    readme_path = ROOT / project / "README.md"
    readme = readme_path.read_text()
    phrase = (f"当前[15 条提示词]({project}_提示词_1209.md)按 10 条生成、5 条迭代写齐"
              "并通过版式预检；逐题 P5/P6 与同语义预算尚待验收。")
    assert phrase in readme
    readme = readme.replace(phrase,
        f"新 10+5 题面已因 P5 初审撤回，保存在[历史尝试](../.pinru-audits/adjustment-20261209-p5/historical/{project}_提示词_1209-p5-10plus5-attempt.md)；当前根目录无合格题集。")
    readme_path.write_text(readme)
    print(project, review["result"], review["sourcePromptSha256"])
