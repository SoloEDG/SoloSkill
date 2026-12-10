"""Bind the current root prompts to independent P5/P6 evidence and the frozen engine."""
import hashlib
import json
import tarfile
from pathlib import Path

audit=Path(__file__).resolve().parent
root=Path("/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-017")
topic_bank=Path("/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt")
question_bank=Path("/Users/cool/.codex/visualizations/2026/11/27/01a21d4b-86ba-73a0-b1c4-477d380ae305/prompt_excerpt.txt")
digest=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_text(encoding="utf-8"))
base=load(audit/"manifest.json")
doc=load(audit/"prompt-manifest.json")
index=load(audit/"trace-index.json")
assert all(digest(root/name)==checksum for name,checksum in base["files"].items())
assert digest(root/"adc-017_提示词_1210.md")==doc["sha256"]
with tarfile.open(audit/"baseline.tar.gz","r:gz") as archive:
    archived={member.name.removeprefix("./"):hashlib.sha256(archive.extractfile(member).read()).hexdigest()
              for member in archive.getmembers() if member.isfile()}
assert archived==base["files"]
targets={entry["id"]:entry["bodySha256"] for entry in doc["tasks"]}
p5={}
p6={}
count_fields=("effectiveCount","effectiveReturnedCalls","validCalls","effectiveToolCalls","effectiveCalls")


def call_ids(row):
    if "effectiveIds" in row:
        return row["effectiveIds"]
    if "effectiveIdsByTool" in row:
        return [item for group in row["effectiveIdsByTool"].values() for item in group]
    if row.get("completed") is True and "returnedIds" in row and "excludedTools" in row:
        return [item for item in row["returnedIds"] if item not in row["excludedTools"]]
    return None


for report in sorted(audit.glob("review-*.json"),key=lambda path:("final" in path.stem,path.name)):
    top=load(report)
    if not isinstance(top,dict):
        continue
    records=top.get("tasks",top.get("subjects",{}))
    if isinstance(top.get("task"),str):
        records={top["task"]:top}
    if not isinstance(records,dict):
        continue
    if top.get("baselineSha256",base["snapshotSha256"])!=base["snapshotSha256"]:
        continue
    for tag,row in records.items():
        if not isinstance(row,dict) or row.get("promptBodySha256")!=targets.get(tag) or tag not in targets:
            continue
        data=({**row,"reportFile":str(report)})
        if any(k in row for k in count_fields):
            previous=p6.get(tag,{})
            if call_ids(data) is not None or call_ids(previous) is None:
                p6[tag]=data
        if any(k in row for k in ("P5","p5","dimensions")) and not row.get("effectiveIds"):
            p5[tag]=data

result=[]
for entry in doc["tasks"]:
    tag=entry["id"]
    five=p5.get(tag,{})
    six=p6.get(tag,{})
    phase=index[tag]
    p5_status=five.get("P5",five.get("p5",five.get("verdict","pending")))
    effective=next((six[k] for k in count_fields if k in six),None)
    trace=phase.get("trace")
    if six.get("traceSha256") and trace:
        assert digest(Path(trace))==six["traceSha256"]
    effective_ids=call_ids(six)
    if effective is not None and effective_ids is not None:
        assert len(effective_ids)==effective and len(set(effective_ids))==effective
        assert set(effective_ids)<=set(phase["raw_returns"])
        declared=six.get("byTool",six.get("countsByTool"))
        if declared:
            actual={}
            for item in effective_ids:
                kind=phase["raw_returns"][item]["type"]
                actual[kind]=1+actual.get(kind,0)
            assert declared==actual,(tag,declared,actual)
    if phase["phase"]!="completed":
        p6_status=phase["phase"]
    elif effective is not None:
        assert effective<=phase["raw_returned_tool_upper_bound"],(tag,effective)
        p6_status="fail" if effective<50 else six.get("P6",six.get("verdict","pending"))
    else:
        p6_status="fail_upper_bound" if phase["raw_returned_tool_upper_bound"]<50 else "pending"
    dimensions=five.get("dimensions",five)
    p5_dimensions={}
    for dimension in ("H1","H2","H3"):
        row=dimensions.get(dimension,"pending")
        p5_dimensions[dimension]=row.get("verdict","pending") if isinstance(row,dict) else row
    result.append({**entry,"independentP5":p5_status,"p5Dimensions":p5_dimensions,"P5Evidence":five,
                                      "P6":p6_status,"effectiveP6":effective,"P6Evidence":six,
                   "effectiveP6Ids":effective_ids,
                   "tracePhase":phase["phase"],"trace":phase.get("trace"),
                   "rawP6UpperBound":phase.get("raw_returned_tool_upper_bound"),
                   "qualification":"unqualified"})
prior=audit/"project_topics.before-reserved.txt"
current=topic_bank.read_bytes()
assert current.startswith(prior.read_bytes())
events=[json.loads(t) for t in current.decode().splitlines() if t and not t.startswith("#")]
for i,row in enumerate(events,1):
    assert row["seq"]==i
assert [e for e in events if e["projectId"]=="adc-017"][-1]["status"]=="baseline_ready"
bank=load(audit/"history-scan.json")
assert digest(question_bank)==bank["sha"]
category_counts={"0-1代码生成":6,"Feature迭代":6}
empty_counts=dict.fromkeys(category_counts,0)
out={
    "schemaVersion":1,
    "project":{
        "id":"adc-017","path":str(root),"domain":"AI Infra 与底层算法",
        "subdirection":["分布式训练数值一致性与训练状态弹性迁移","流式 Parser 任意切分状态机",
                        "C/C++/Rust 极限性能优化","无提示统计不变量排障"],
        "stack":["Python 标准库","C++20","Apple Clang","macOS ARM64"],
        "snapshotSha256":base["snapshotSha256"],"baselineRevision":str(audit/"baseline.tar.gz"),
        "capacityLog":str(audit/"capacity.md"),
    },
    "checks":[
        {"command":"make check","result":"pass","tests":25,"log":"baseline.log"},
        {"command":"make bench","result":"pass","observation":"串行与三个进程的状态严格一致","log":"baseline.log"},
        {"command":"make sanitize PYTHON=python3.11","result":"pass","tests":11,"log":"baseline.log"},
        {"command":"node check-prompts.mjs <根题面> --counts-file=<题量 JSON>",
         "result":"pass","log":"prompt-format.log"},
    ],
    "requestedCounts":category_counts,
    "formattedPrompt":{
        "path":str(root/"adc-017_提示词_1210.md"),"sha256":doc["sha256"],"counts":category_counts,
        "status":"formatted_pending_qualification","assessments":result,
    },
    "suiteStatus":"not_qualified",
    "candidateCounts":empty_counts,
    "qualifiedCounts":empty_counts,
    "tasks":[],
    "researchGoals":[],
    "historicalTasks":[],
    "history":{
        "platform":bank["platform"],"fullDetails":bank["details"],"txtRecords":bank["count"],
        "reviewedPositiveAndNegativeSamples":26,"logs":["history-scan.json","capacity.md"],
    },
    "projectTopicBank":{
        "path":str(topic_bank),"topicId":"adc-017-monotone-alignment-training","revision":3,"status":"baseline_ready",
        "shaBefore":digest(prior),"shaAfter":digest(topic_bank),"projects":len({z["topicId"] for z in events}),
        "events":len(events),"logs":["capacity.md","topic-bank.log"],
    },
    "promptBank":{
        "path":str(question_bank),"recordsBefore":bank["count"],"recordsAfter":bank["count"],"added":0,
        "shaBefore":bank["sha"],"shaAfter":digest(question_bank),"status":"no_candidate_eligible",
    },
}
(audit/"acceptance.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n")
for task in result:
    print(task["id"],task["independentP5"],task["P6"],task["effectiveP6"],task["tracePhase"],task["rawP6UpperBound"])
