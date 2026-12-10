"""Extract a conservative upper bound before independent relevance classification."""
from collections import Counter
import json
from pathlib import Path

audit=Path(__file__).resolve().parent
unchanged={"gen-01","feature-01","feature-02"}
result={}
for task in json.loads((audit/"prompt-manifest.json").read_text())["tasks"]:
    name=task["id"]
    root=audit/("p6" if name in unchanged else "p6-final")/name
    if not (root/"meta.json").exists():
        result[name]={"phase":"queued"}
        continue
    meta=json.loads((root/"meta.json").read_text())
    assert meta["promptBodySha256"]==task["bodySha256"]
    events=[]
    if (root/"trace.jsonl").exists():
        for line in (root/"trace.jsonl").read_text().splitlines():
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    started={}
    returns={}
    categories={"command_execution","file_change","mcp_tool_call","web_search","dynamic_tool_call",
                "collab_tool_call","image_view","image_generation","code_interpreter"}
    for i,event in enumerate(events,1):
        item=event.get("item",{})
        if item.get("type") not in categories:
            continue
        name_id=item["id"]
        if event["type"]=="item.started":
            started[name_id]=str(i)
        if event["type"]=="item.completed":
            returns[name_id]={"type":item["type"],"line":i,"start_line":started.get(name_id),
                              "status":item.get("status"),"exit":item.get("exit_code")}
    completed=any(e["type"]=="turn.completed" for e in events)
    end=meta.get("exit")
    result[name]={"phase":"completed" if completed and end==0 else "running" if end is None else "incomplete",
                  "exit":end,"raw_returned_tool_upper_bound":len(returns),
                  "types":dict(Counter(x["type"] for x in returns.values())),
                  "raw_returns":returns,"trace":str(root/"trace.jsonl"),
                  "thread":next((e["thread_id"] for e in events if e["type"]=="thread.started"),None)}
(audit/"trace-index.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
for key,row in result.items():
    print(key,row["phase"],row.get("raw_returned_tool_upper_bound","–"))
