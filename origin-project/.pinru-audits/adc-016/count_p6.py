"""Index raw solver calls. Human relevance and implementation acceptance remain separate."""
import json
from pathlib import Path
from collections import Counter

audit=Path(__file__).resolve().parent
tool_types={"command_execution","file_change","mcp_tool_call","web_search"}
index={}
reviews={}
for report in sorted(audit.glob("p6-review-*.json")):
    for name, item in json.loads(report.read_text()).items():
        assert name not in reviews
        reviews[name] = (report, item)
for case in sorted((audit/"p6").iterdir()):
    trace=case/"trace.jsonl"
    meta=json.loads((case/"meta.json").read_text())
    records={}
    started=set()
    signatures=set()
    thread=None
    usage=None
    issues=[]
    finished=False
    for lineno,line in enumerate(trace.read_text().splitlines(),1):
        if not line.strip():
            continue
        try:
            event=json.loads(line)
        except json.JSONDecodeError:
            issues.append({"line":lineno,"error":"incomplete JSON"})
            continue
        kind=event.get("type")
        if kind=="thread.started":
            thread=event["thread_id"]
        if kind=="turn.completed":
            finished=True
            usage=event.get("usage")
        if kind=="turn.failed":
            issues.append(event.get("error"))
        item=event.get("item",{})
        if item.get("type") not in tool_types:
            continue
        ident=item["id"]
        if kind=="item.started":
            started.add(ident)
            continue
        if kind!="item.completed":
            continue
        tool=item["type"]
        signature=item.get("command") if tool=="command_execution" else None
        if ident in records:
            issues.append({"line":lineno,"error":"duplicate completion","item":ident})
            continue
        state=item.get("status")
        reason="已返回的工具调用；需确认相关性和无拆分"
        included=True
        if state in ("in_progress","cancelled") or item.get("exit_code",-1) is None:
            reason="没有完整返回状态"
            included=False
        elif signature and signature in signatures:
            reason="原样重复命令；保守排除，需人工确认前置状态是否已改变"
            included=False
        elif signature and any(s in signature for s in ("sleep ", "write_stdin(", "poll_status")) and not any(s in signature for s in ("test", "python", "make")):
            reason="等待或轮询"
            included=False
        if signature:
            signatures.add(signature)
        records[ident]={"line":lineno,"tool":tool,"status":state,
                        "exitCode":item.get("exit_code"),"upperBoundIncluded":included,"reason":reason}
    counts=Counter(x["tool"] for x in records.values() if x["upperBoundIncluded"])
    complete="exit" in meta and meta["exit"]==0 and finished
    independent=None
    if case.name in reviews:
        report, independent=reviews[case.name]
        counted=independent["countedIds"]
        assert complete and len(counted)==len(set(counted))==independent["effectiveToolCalls"]
        assert set(counted) <= records.keys()
        independent={"source":str(report),**independent}
    index[case.name]={"thread":thread,"trace":str(trace),"meta":str(case/"meta.json"),
                      "complete":complete,"usage":usage,"issues":issues,
                      "returnedToolEvents":len(records),"toolUpperBound":sum(counts.values()) if complete else None,
                      "effectiveToolCalls":independent["effectiveToolCalls"] if independent else None,
                      "independentReview":independent,"byToolUpperBound":dict(counts),"exclusions":len(records)-sum(counts.values()),
                      "startedWithoutReturn":sorted(started-records.keys()),"calls":records}
(audit/"p6-count-index.json").write_text(json.dumps(index,ensure_ascii=False,indent=2)+"\n")
for key,v in index.items():
    print(key,("completed" if v["complete"] else "running or failed"),v["returnedToolEvents"],
          v["toolUpperBound"],v["effectiveToolCalls"],v["issues"])
