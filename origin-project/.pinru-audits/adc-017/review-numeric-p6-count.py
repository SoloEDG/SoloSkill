"""Verify trace identities and write the independent returned-call inventory."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent
BASELINE = json.loads((ROOT/"manifest.json").read_text())["snapshotSha256"]
RUNS = {
    ("p6", "gen-01"): ("drafts", {"item_8":"unchanged source repeat and environment inspection"}, "pass"),
    ("p6", "feature-01"): ("drafts", {"item_6":"only rereads of unchanged files"}, "pass"),
    ("p6", "feature-02"): ("drafts", {"item_10":"unchanged source repeat and environment inspection",
                                    "item_44":"typo importing a nonexistent module; no task output",
                                    "item_53":"invalid patch syntax; no change or verification"}, "pass"),
    ("p6", "feature-04"): ("drafts", {"item_6":"only repeat of unchanged earlier source and tests",
                                     "item_11":"only repeat of unchanged source and tool lookup"}, "pass"),
    ("p6-final", "feature-04"): ("final-drafts", {}, "pass"),
    ("p6-final", "gen-02"): ("final-drafts", {"item_5":"only rereads of unchanged files",
                                            "item_9":"only rereads of unchanged files"}, "pass"),
    ("p6-final", "feature-06"): ("final-drafts", {"item_5":"only repeated source and unsuccessful git lookup"}, "pass"),
}

def review(directory, task, source, exclude, objectives):
    case = ROOT/directory/task
    body = (ROOT/source/f"{task}.txt").read_bytes().strip()
    body_sha = hashlib.sha256(body).hexdigest()
    result = dict(promptBodySha256=body_sha, directory=f"{directory}/{task}", rejectedCalls=exclude)
    meta_path = case/"meta.json"
    if not meta_path.is_file():
        return {**result,"P6":"pending","status":"not launched"}
    meta = json.loads(meta_path.read_text())
    assert meta["baselineSha256"] == BASELINE
    assert meta["promptBodySha256"] == body_sha
    assert (case/"prompt.txt").read_bytes().partition(b"\n\n")[2].strip() == body
    events = []
    for line in (case/"trace.jsonl").read_text().splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            if "exit" in meta:
                raise
    kinds = {"command_execution","file_change","mcp_tool_call","web_search","dynamic_tool_call"}
    started, completed = {}, {}
    for event in events:
        item = event.get("item",{})
        tool = item.get("type")
        if tool not in kinds:
            continue
        if event["type"] == "item.started":
            started[item["id"]] = tool
        if event["type"] == "item.completed":
            completed[item["id"]] = tool
    result["returnedUniqueGross"] = len(completed)
    result["onlyStartedIds"] = list(started.keys() - completed.keys())
    if objectives is None or "exit" not in meta:
        return {**result,"P6":"pending","status":"running" if "exit" not in meta else "pending independent classification"}
    assert any(e["type"] == "turn.completed" for e in events)
    assert meta["exit"] == 0
    assert not (exclude.keys() - completed.keys())
    effective = {}
    for identity, kind in completed.items():
        if identity not in exclude:
            effective.setdefault(kind,[]).append(identity)
    count = sum(map(len,effective.values()))
    return {
        **result,"effectiveIdsByTool":effective,"effectiveCount":count,"effectiveCalls":count,
        "objectiveCoverage":objectives,"P6":"pass" if count >= 50 and objectives == "pass" else "fail",
    }

if __name__ == "__main__":
    checked = {f"{directory}/{task}":review(directory,task,*config) for (directory,task),config in RUNS.items()}
    final_ids = {
        "gen-01":"p6/gen-01", "feature-01":"p6/feature-01", "feature-02":"p6/feature-02",
        "feature-04":"p6-final/feature-04", "gen-02":"p6-final/gen-02", "feature-06":"p6-final/feature-06",
    }
    tasks = {task:checked[run] for task,run in final_ids.items()}
    for task,record in tasks.items():
        body = (ROOT/"final-drafts"/f"{task}.txt").read_bytes().strip()
        assert hashlib.sha256(body).hexdigest() == record["promptBodySha256"]
    out = dict(baselineSha256=BASELINE,report="review-numeric-p6.md",tasks=tasks,runs=checked)
    (ROOT/"review-numeric-p6.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n")
    for name,value in checked.items():
        print(name,value.get("returnedUniqueGross"),value.get("effectiveCount"),value["P6"])
