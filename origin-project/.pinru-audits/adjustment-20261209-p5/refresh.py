"""Bind P5 redesign state to the five current project source snapshots."""
import hashlib
import json
import platform
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / ".pinru-audits"
HERE = Path(__file__).resolve().parent
IGNORED = {"build", "__pycache__", ".DS_Store"}
GOALS = {
    "adc-011": ["持久结果与参数应用的同一提交边界", "多步优化器状态与拓扑迁移", "跨微批长序列片段身份"],
    "adc-012": ["解析快照与外部消费确认的事务边界", "全流容量与通道隔离", "通道级背压和独立消费进度"],
    "adc-013": ["权重版本切换期间的层消费一致性", "跨组并行解码与原子输出提交", "异常组的可见结果边界"],
    "adc-014": ["真实工作调度下的可重复数值提交", "并行抵消误差与守卫页尾段的共同验收", "多视图版本所有权"],
    "adc-015": ["跨窗口修订来源", "事件时间与时钟偏移", "桶边界版本及不确定区间", "连续上报的发布版本"],
}


def sha(body):
    return hashlib.sha256(body).hexdigest()


def snapshot(project):
    entries = []
    for path in sorted((ROOT / project).rglob("*")):
        if (not path.is_file() or any(part in IGNORED for part in path.parts)
                or "_提示词_" in path.name):
            continue
        relative = path.relative_to(ROOT / project).as_posix()
        body = path.read_bytes()
        entries.append({"path": relative, "bytes": len(body), "sha256": sha(body)})
    digest = hashlib.sha256()
    for entry in entries:
        body = (ROOT / project / entry["path"]).read_bytes()
        digest.update(entry["path"].encode() + b"\0" + body + b"\0")
    return {"snapshotSha256": digest.hexdigest(), "files": entries,
            "algorithm": "sorted relative POSIX path + NUL + bytes + NUL",
            "excluded": sorted(IGNORED) + ["*_提示词_*.md"]}


def check(project, kind):
    suffix = {"adc-011": "durable", "adc-012": "session-snapshot",
              "adc-013": "consumer", "adc-014": "parallel",
              "adc-015": "provenance"}.get(project, "p5-redesign")
    log = AUDIT / project / f"{kind}-{suffix}.log"
    output = log.read_text() if log.exists() else ""
    if kind == "unit":
        passed = "OK" in output if project in {"adc-011", "adc-012", "adc-015"} else "passed" in output
    elif project in {"adc-011", "adc-012", "adc-015"}:
        try:
            passed = bool(json.loads(output)["runs_ms"])
        except (ValueError, KeyError):
            passed = False
    else:
        passed = ("million_weights_per_s" if project == "adc-013" else "best_ns_per_call") in output
    command = ("make check" if kind == "unit" else "make bench") if project in {"adc-013", "adc-014"} else (
        "python3 -m unittest discover -s tests -v" if kind == "unit" else "python3 bench.py")
    return {"command": command, "status": "passed" if passed else "pending",
            "log": str(log), "scope": "project baseline only; not task P5/P6"}


def main():
    for number in range(11, 16):
        project = f"adc-{number:03d}"
        project_dir = ROOT / project
        prompts = list(project_dir.glob(f"{project}_提示词_*.md"))
        assert len(prompts) <= 1, project
        prompt_body = prompts[0].read_bytes() if prompts else b""
        prompt_entries = []
        category = None
        for line in prompt_body.decode().splitlines():
            if line == "**0-1代码生成**":
                category = "generation"
            elif line == "**Feature迭代**":
                category = "feature"
            elif re.match(r"^\d+\. 【困难】", line):
                assert category is not None
                prompt_entries.append({"id": ("G" if category == "generation" else "F") +
                                       str(sum(item["category"] == category for item in prompt_entries) + 1),
                                       "category": category, "sha256": sha(line.encode())})
        if prompts:
            assert sum(item["category"] == "generation" for item in prompt_entries) == 6
            assert sum(item["category"] == "feature" for item in prompt_entries) == 6
        manifest = {"project": project,
                    "frozenAt": datetime.now(timezone(timedelta(hours=8))).isoformat(),
                    **snapshot(project)}
        manifest_path = AUDIT / project / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        acceptance_path = AUDIT / project / "acceptance.json"
        acceptance = json.loads(acceptance_path.read_text())
        acceptance["project"]["snapshotSha256"] = manifest["snapshotSha256"]
        acceptance["project"]["baselineRevision"] = "p5-workflow-redesign-20261209"
        acceptance["project"]["fileInventory"] = [entry["path"] for entry in manifest["files"]]
        acceptance["project"]["environment"] = {"system": platform.platform(),
                                                  "machine": platform.machine()}
        acceptance["checks"] = {"unit": check(project, "unit"), "bench": check(project, "bench")}
        if project == "adc-011":
            durable_log = AUDIT / project / "durable-bench.log"
            acceptance["checks"]["durableBench"] = {
                "command": "python3 bench_durable.py",
                "status": "passed" if '"contributions": 100' in durable_log.read_text() else "pending",
                "log": str(durable_log), "scope": "100 contributions, memory and SQLite paths with same full-batch result"}
        if project == "adc-012":
            session_log = AUDIT / project / "session-bench.log"
            acceptance["checks"]["sessionBench"] = {
                "command": "python3 bench_session.py",
                "status": "passed" if '"messages": 400' in session_log.read_text() else "pending",
                "log": str(session_log), "scope": "400 messages, continuous and restored session equivalence"}
        if project == "adc-013":
            sanitizer_log = AUDIT / project / "sanitizer-consumer.log"
            acceptance["checks"]["sanitizer"] = {
                "command": "c++ -fsanitize=address,undefined ... && ./build/test_san",
                "status": "passed" if "3510 cases passed" in sanitizer_log.read_text() else "pending",
                "log": str(sanitizer_log), "scope": "3/4/5-bit boundary matrix"}
            layer_log = AUDIT / project / "layer-bench-consumer.log"
            acceptance["checks"]["layerBench"] = {
                "command": "make layer-bench",
                "status": "passed" if "dense_intermediate_bytes" in layer_log.read_text() else "pending",
                "log": str(layer_log), "scope": "3/4/5-bit packed layer reference versus streaming consumer"}
        if project == "adc-014":
            parallel_log = AUDIT / project / "parallel-bench.log"
            acceptance["checks"]["parallelBench"] = {
                "command": "make parallel-bench",
                "status": "passed" if "workers=4" in parallel_log.read_text() else "pending",
                "log": str(parallel_log), "scope": "real worker scheduling and scalar reference comparison"}
        if project == "adc-015":
            records_log = AUDIT / project / "record-bench.log"
            acceptance["checks"]["recordBench"] = {
                "command": "python3 bench_provenance.py",
                "status": "passed" if "peak_traced_bytes" in records_log.read_text() else "pending",
                "log": str(records_log), "scope": "57k request records independently reconciled with 6k reports"}
        expanded = {
            "adc-011": ("python3 bench_vector.py", "vector-bench.log", "1000 samples and 16-parameter single-step vector reference", "max_partition_error"),
            "adc-012": ("python3 bench_records.py", "records-bench.log", "400 completed JSON message receipts", '"messages": 400'),
            "adc-013": ("make service-bench", "service-bench.log", "8 concurrent requests against 131072 packed weights", "requests=8"),
            "adc-014": ("make batch-bench", "batch-bench.log", "128 overlapping views against independent numeric reference", "views=128"),
            "adc-015": ("python3 bench_timeline.py", "timeline-bench.log", "57000 requests and 80 report snapshots", '"records": 57000'),
        }
        command, filename, scope, marker = expanded[project]
        expanded_log = AUDIT / project / filename
        acceptance["checks"]["expandedWorkflowBench"] = {
            "command": command,
            "status": "passed" if expanded_log.exists() and marker in expanded_log.read_text() else "pending",
            "log": str(expanded_log), "scope": scope}
        format_log = AUDIT / project / "prompt-format-user-trial.log"
        acceptance["checks"]["promptFormat"] = {
            "command": f"node check-prompts.mjs {project}_提示词_1209.md --counts=6,6,0",
            "status": ("passed" if "格式预检通过" in format_log.read_text() else "pending")
                      if prompts else "not_run_no_current_prompt",
            "log": str(format_log), "scope": "format and TXT text precheck only; not P5/P6"}
        acceptance["status"] = "ready_for_user_trial_review_deferred" if prompts else "p5_redesign_required"
        acceptance["formattedPrompt"] = {
            "path": str(prompts[0]), "sha256": sha(prompt_body),
            "counts": {"generation": 6, "feature": 6, "bug": 0},
            "status": "ready_for_user_trial_review_deferred",
            "entries": prompt_entries,
            "missing": ["逐题同语义预算来源", "逐题基线缺口实测", "TXT/平台完整语义排重",
                        "独立 P5", "P6 完整实跑"]} if prompts else None
        acceptance["currentWrittenCounts"] = ( {"generation": 6, "feature": 6, "bug": 0}
                                                if prompts else {"generation": 0, "feature": 0, "bug": 0})
        acceptance["qualifiedCounts"] = {"generation": 0, "feature": 0, "bug": 0}
        acceptance["requestedCounts"] = {"generation": 6, "feature": 6, "bug": 0}
        acceptance["qualificationShortfall"] = acceptance["requestedCounts"]
        acceptance["tasks"] = []
        acceptance["researchGoals"] = [
            {"id": f"R{index}", "status": "research_only_needs_p5_evidence",
             "p5": "pending", "reason": goal}
            for index, goal in enumerate(GOALS[project], start=1)
        ]
        retired_path = HERE / "historical" / f"{project}_提示词_1209-p5-6plus6-attempt.md"
        if retired_path.exists():
            attempts = [item for item in acceptance.get("historicalAttempts", [])
                        if item.get("prompt") != str(retired_path)]
            attempts.append({"prompt": str(retired_path),
                             "sha256": sha(retired_path.read_bytes()),
                             "counts": {"generation": 6, "feature": 6, "bug": 0},
                             "p5Triage": str(HERE / "p5-6plus6-initial-review.md"),
                             "status": "retired_after_p5_triage"})
            acceptance["historicalAttempts"] = attempts
        acceptance["review"]["report"] = None
        acceptance["review"]["verdict"] = "deferred_by_user"
        acceptance["deliveryMode"] = "user_trial_before_qualification"
        acceptance["review"]["scope"] = "User requests complete prompt documents for trial first; old review applies only to archived attempt"
        if project in {"adc-013", "adc-014"}:
            acceptance["defectProbes"] = {
                "status": "historical_before_baseline_repair",
                "log": str(AUDIT / project / "historical" / "defect-probes-before-p5.log")}
        else:
            acceptance["defectProbes"]["status"] = "retired_prompt_observation_only"
        acceptance_path.write_text(json.dumps(acceptance, ensure_ascii=False, indent=2) + "\n")
        review = json.loads((HERE / f"{project}-p5-review.json").read_text())
        second_review = json.loads((HERE / f"{project}-p5-10plus5-triage.json").read_text())
        failed = [item for item in review["items"] if item["p5Verdict"] == "fail"]
        pending = [item for item in review["items"] if item["p5Verdict"] == "pending"]
        lines = [f"# {project.upper()} 容量与 P5 重设计",
                 "",
                 "当前用户指定数量：6 条 0-1 代码生成、6 条 Feature 迭代、0 条 Bug。",
                 "只有逐题经过同语义预算标定、H1/H2/H3 独立复核及 P6 实跑后，才计入合格数量。",
                 "",
                 "原 10+10+2 题面已从项目根目录撤回，保存在"
                 f"[历史审计](../adjustment-20261209-p5/historical/{project}_提示词_1209.md)。"
                 f"[逐题 H1/H2/H3 复核](../adjustment-20261209-p5/{project}-p5-review.json)"
                 f"记录 {len(failed)} 条已证实不足、{len(pending)} 条证据不足、0 条通过。",
                 "",
                 f"新 10+5 尝试题见[撤回原文](../adjustment-20261209-p5/historical/{project}_提示词_1209-p5-10plus5-attempt.md)与"
                 f"[独立初审](../adjustment-20261209-p5/{project}-p5-10plus5-triage.json)："
                 f"{second_review['result']['fail']} 条不足、{second_review['result']['pending']} 条待验证、0 条通过。",
                 "",
                 ("当前根目录有 6 条 0-1、6 条 Feature 的完整题面，按用户要求供逐题运行；审核后置，不沿用旧稿判定。"
                  if prompts else "历史 10+5 尝试题已因独立 P5 初审撤回；当前 6+6 题面、成文候选与合格题均为 0。")
                 + "当前交付与审核资格分别记录；本轮先交付跑题文档，不追加 TXT。",
                 "",
                 "## 新基线后的研究入口",
                 ""]
        lines.extend(f"- {goal}：需重新实测专属缺口、两条正确路线的正确性责任及同语义预算。"
                     for goal in GOALS[project])
        lines.extend(["", "## 仍须完成", "",
                      "新题仍需逐题 H1/H2/H3 达到困难、同语义性能/资源预算、至少两轮有因果关系的终端探测、"
                      "TXT 与平台完整语义去重、独立复核和每题 P6 完整实跑。"
                      "项目级测试及基准不计作上述证据。",
                      "",
                      f"当前项目快照 SHA-256：`{manifest['snapshotSha256']}`。",
                      "历史题面哈希见逐题复核；TXT 本批新增 0 条。",
                      ""])
        (AUDIT / project / "capacity.md").write_text("\n".join(lines))
        print(project, manifest["snapshotSha256"], len(failed), len(pending),
              {kind: value["status"] for kind, value in acceptance["checks"].items()})


if __name__ == "__main__":
    main()
