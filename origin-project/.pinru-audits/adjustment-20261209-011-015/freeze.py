"""Freeze the five new project baselines and their formatted prompt documents."""
import hashlib
import json
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / ".pinru-audits"
BANK = Path("/Users/cool/.codex/visualizations/2026/11/27/01a21d4b-86ba-73a0-b1c4-477d380ae305/prompt_excerpt.txt")
META = {
    "adc-011": ("分布式训练数值一致性与训练状态弹性迁移", "Python 3 standard library"),
    "adc-012": ("流式 Parser 任意切分状态机", "Python 3 standard library"),
    "adc-013": ("C/C++/Rust 极限性能优化", "C++20, AArch64 NEON when available"),
    "adc-014": ("C/C++/Rust 极限性能优化", "C++20, AArch64 NEON, POSIX guard pages"),
    "adc-015": ("无提示统计不变量排障", "Python 3 standard library"),
}
CATEGORIES = (("0-1代码生成", "generation", 10), ("Feature迭代", "feature", 10),
              ("Bug修复", "bug", 2))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def prompt_items(body):
    section = None
    result = []
    for line in body.splitlines():
        if line.startswith("**") and line.endswith("**"):
            section = line.strip("*")
        match = re.match(r"^(\d+)\. 【困难】(.+)$", line)
        if match:
            result.append({"id": f"{section}:{int(match.group(1)):02d}",
                           "category": section, "textSha256": sha(match.group(2).encode()),
                           "observation": match.group(2).split("。", 1)[0]})
    for category, _, count in CATEGORIES:
        assert sum(item["category"] == category for item in result) == count
    return result


def inventory(project):
    entries = []
    for file in sorted((ROOT / project).rglob("*")):
        if not file.is_file() or any(part in ("build", "__pycache__") for part in file.parts):
            continue
        relative = file.relative_to(ROOT / project).as_posix()
        body = file.read_bytes()
        entries.append({"path": relative, "bytes": len(body), "sha256": sha(body)})
    digest = hashlib.sha256()
    for entry in entries:
        relative = entry["path"]
        body = (ROOT / project / relative).read_bytes()
        digest.update(relative.encode() + b"\0" + body + b"\0")
    return {"snapshotSha256": digest.hexdigest(), "files": entries,
            "algorithm": "sorted relative POSIX path + NUL + bytes + NUL",
            "excluded": ["build", "__pycache__"]}


def main():
    bank_body = BANK.read_bytes()
    bank_count = len(re.findall(rb"(?m)^\d+\. ", bank_body))
    assert bank_count == 1202, bank_count
    environment = {"system": platform.platform(), "machine": platform.machine(),
                   "python": sys.version.split()[0],
                   "compiler": subprocess.check_output(["c++", "--version"], text=True).splitlines()[0]}
    now = datetime.now(timezone(timedelta(hours=8))).isoformat()
    for project, (subdirection, stack) in META.items():
        directory = AUDIT / project
        prompt = ROOT / project / f"{project}_提示词_1209.md"
        content = prompt.read_text()
        items = prompt_items(content)
        snapshot = inventory(project)
        manifest = {"project": project, "frozenAt": now, **snapshot}
        (directory / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        counts = {key: count for _, key, count in CATEGORIES}
        checks = {}
        for kind in ("unit", "bench"):
            log = directory / f"{kind}.log"
            output = log.read_text() if log.exists() else ""
            if kind == "unit":
                evidence_ok = "OK" in output if project in ("adc-011", "adc-012", "adc-015") else "passed" in output
            elif project in ("adc-011", "adc-012", "adc-015"):
                try:
                    evidence_ok = bool(json.loads(output)["runs_ms"])
                except (ValueError, KeyError):
                    evidence_ok = False
            else:
                evidence_ok = ("million_weights_per_s" if project == "adc-013" else "best_ns_per_call") in output
            checks[kind] = {"command": ("make check" if kind == "unit" else "make bench")
                            if project in ("adc-013", "adc-014")
                            else ("python3 -m unittest discover -s tests -v" if kind == "unit" else "python3 bench.py"),
                            "status": "passed" if evidence_ok else "pending",
                            "log": str(log)}
        format_log = directory / "prompt-format.log"
        checks["promptFormat"] = {"command": f"node check-prompts.mjs {prompt.name} --counts=10,10,2",
                                  "status": "passed" if format_log.exists() and
                                  "格式预检通过" in format_log.read_text() else "pending",
                                  "log": str(format_log)}
        if project == "adc-015":
            candidate_log = directory / "candidate-cli.log"
            candidate_result = json.loads(candidate_log.read_text()) if candidate_log.exists() else {}
            checks["candidateCli"] = {"command": "python3 -m adc015 --candidate <audit candidate JSON>",
                                      "status": "passed" if candidate_result.get("verification", {}).get("accepted")
                                      else "pending", "log": str(candidate_log)}
        acceptance = {
            "schemaVersion": 2,
            "status": "formatted_prompts_pending_qualification",
            "project": {"id": project, "domain": "AI Infra 与底层算法",
                        "subdirection": subdirection, "stack": stack,
                        "snapshotSha256": snapshot["snapshotSha256"],
                        "manifest": str(directory / "manifest.json"),
                        "capacityLog": str(directory / "capacity.md"),
                        "environment": environment},
            "requestedCounts": counts, "currentWrittenCounts": counts,
            "qualifiedCounts": {key: 0 for key in counts},
            "qualificationShortfall": counts,
            "researchGoals": [], "tasks": [], "historicalTasks": [],
            "formattedPrompt": {"path": str(prompt), "sha256": sha(prompt.read_bytes()),
                                "status": "formatted_pending_qualification",
                                "counts": counts, "items": items,
                                "missing": ["per-task same-semantic sourced budget",
                                            "full semantic TXT and platform history dedup",
                                            "independent P5", "per-task P6 complete solve trace"]},
            "checks": checks,
            "defectProbes": {"status": "observed_only_not_task_qualification",
                             "log": str(directory / "defect-probes.log")},
            "promptBank": {"path": str(BANK), "sha256": sha(bank_body),
                           "currentCount": bank_count, "newEntries": 0,
                           "status": "not_archived_qualification_pending"},
            "review": {"independent": False, "P5": "not_executed",
                       "P6": {"status": "not_executed", "effectiveToolCalls": None},
                       "verdict": "pending"}}
        (directory / "acceptance.json").write_text(json.dumps(acceptance, ensure_ascii=False, indent=2) + "\n")
        rows = []
        for category, _, count in CATEGORIES:
            rows.append(f"## {category}（{count}）")
            rows.extend(f"- {item['id']}：{item['observation']}"
                        for item in items if item["category"] == category)
            rows.append("")
        capacity = (f"# {project.upper()} 题目容量与状态\n\n"
                    f"领域：AI Infra 与底层算法；子方向：{subdirection}。\n\n"
                    f"当前题面：[项目根目录文档](../../{project}/{prompt.name})，格式数量为 10+10+2。"
                    "以下逐条列出题面所依据的可观察现状，尚未计入成文候选或合格题。"
                    "每题的专属缺口、同语义预算、H1–H3 与 P6 仍须独立验证；不得用项目级基准替代。\n\n"
                    + "\n".join(rows)
                    + f"项目快照 SHA-256：`{snapshot['snapshotSha256']}`；题面 SHA-256：`{sha(prompt.read_bytes())}`。"
                    f" TXT 仍为 {bank_count} 条，本项目新增 0 条。\n")
        (directory / "capacity.md").write_text(capacity)
        print(project, snapshot["snapshotSha256"], sha(prompt.read_bytes()), len(items))


if __name__ == "__main__":
    main()
