"""Combine immutable subject links and the measured qualification records."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

audit=Path(__file__).resolve().parent
project=audit.parent.parent/"adc-016"
document=project/"adc-016_提示词_1210.md"
script_document=audit/document.name
doc_data=script_document.read_bytes()
digest=sha256(doc_data).hexdigest()
if document.exists():
    assert document.read_bytes()==doc_data
subjects=re.findall(r"^\d+\. 【困难】(.+)$",doc_data.decode(),re.M)
assert len(subjects)==12
counts=json.loads((audit/"counts.json").read_text())
manifest=json.loads((audit/"manifest.json").read_text())
for file,hashcode in manifest["files"].items():
    assert sha256((project/file).read_bytes()).hexdigest()==hashcode
topics=[json.loads(l) for l in (audit/"topic-bank.log").read_text().splitlines()]
local=json.loads((audit/"history-scan.json").read_text())
platform=json.loads((audit/"platform-live.json").read_text())["status"]
p6=json.loads((audit/"p6-count-index.json").read_text())
reviews=json.loads((audit/"review-verdicts.json").read_text()) if (audit/"review-verdicts.json").exists() else {}
checks1=json.loads((audit/"probe-1.json").read_text())
checks2=json.loads((audit/"probe-2-final.json").read_text())
checks3=json.loads((audit/"probe-3.json").read_text())
dirs=["分布式训练数值一致性与训练状态弹性迁移","流式 Parser 任意切分状态机",
      "C/C++/Rust 极限性能优化","无提示统计不变量排障"]
map_dir=[0,1,2,2,3,3,0,0,1,1,2,3]
cases=[]
for i,subject in enumerate(subjects):
    key=f"{'gen' if i<6 else 'feature'}-{i%6+1:02d}"
    review=reviews.get(key,{})
    workload=p6.get(key,{})
    norms=review.get("p5Dimensions",["待验证"]*3)
    dims={h:{"level":name,"verdict":{"困难":"pass","地狱":"pass","不足困难":"fail"}.get(name,"pending"),
             "evidence":review.get("report")} for h,name in zip(("H1","H2","H3"),norms)}
    p5_verdict="fail" if any(x["verdict"]=="fail" for x in dims.values()) else (
        "pass" if all(x["verdict"]=="pass" for x in dims.values()) else "pending")
    p6_review=workload.get("independentReview") or {}
    exact=workload.get("effectiveToolCalls")
    insufficient=workload.get("complete") and (workload["returnedToolEvents"]<50 or
                                                (exact is not None and exact<50))
    cases.append({
        "id":key,"category":list(counts)[i//6],"platformTaskType":"功能开发",
        "subdirection":dirs[map_dir[i]],"difficulty":"pending",
        "baselineSnapshotSha256":manifest["snapshotSha256"],
        "bodySha256":sha256(subject.encode()).hexdigest(),
        "promptQuotes":[subject],
        "baselineEvidence":checks1[key],
        "terminalProbes":{"first":{"command":"python3 probe.py baseline","log":"probe-1.json"},
                          "second":{"command":"python3 probe.py followup","log":"probe-2-final.json","observation":checks2[key]},
                          "additional":checks3.get(key),"decisionEvidence":"probe-decisions.md"},
        "objectives":{"thresholdSource":"probe-decisions.md","independentScopeAssessment":review.get("report"),
                      "referenceValidated":review.get("budget","pending"),
                      "isolatedImplementationAcceptance":p6_review.get("implementationVerdict","pending")},
        "dedup":{"source":"dedup.md","status":"covered_account_AI_infra_and_matching_cross_domain_texts"},
        "p5Dimensions":dims,"p5":p5_verdict,"p6Workload":{
            **{k:v for k,v in workload.items() if k!="calls"},
            "state":("failed_below_threshold" if insufficient else "pending_final_code_and_count_review") if workload.get("complete") else
                     ("running_or_incomplete" if workload else "not_executed"),
            "effectiveToolCalls":workload.get("effectiveToolCalls"),
            "validityEvidenceFile":"p6-count-index.json"},
        "independentReview":{"independent":bool(review),"report":review.get("report"),
                             "reviewer":review.get("reviewer"),"summary":review.get("summary"),
                             "verdict":"fail" if p5_verdict=="fail" or insufficient else "pending"},
        "status":"rejected_p5_or_p6" if p5_verdict=="fail" or insufficient else "pending_qualification",
    })
stage_counts=defaultdict(int)
for case in cases:
    stage_counts[case["status"]]+=1
data={
    "schemaVersion":2,
    "project":{"projectId":"adc-016","name":"延迟标签训练回放台","domain":"AI Infra 与底层算法",
               "subdirection":dirs,"stack":"Python 3.9.6/C++20/Clang 21/Make/macOS ARM64",
               "snapshotSha256":manifest["snapshotSha256"],"baselineRevision":manifest["snapshotSha256"][:12],
               "fileManifest":"manifest.json","sourceArchive":"baseline.tar.gz","capacityLog":"capacity.md"},
    "requestedCounts":counts,"qualifiedCounts":dict.fromkeys(counts,0),
    "researchGoals":[],
    "formattedPrompt":{"path":str(document) if document.exists() else None,"archive":str(script_document),
                       "sha256":digest,"counts":counts,"status":"formatted_pending_qualification",
                       "eligibilityCounts":dict(stage_counts),
                       "note":"逐题判退的文本只保留完整题面版式和试跑绑定，均已淘汰出有效候选；没有合格题。"},
    "tasks":[],"historicalTasks":[],
    "trialAssessments":cases,
    "checks":[{"command":"make check bench sanitize","status":"pass","environment":"Mac16,10 ARM64",
               "log":"baseline.log","verificationLog":"verification-final.log","independentReview":"baseline-review-final.md","counts":{"unit_and_integration":10,"sanitizer_suite":10},
               "reference":"seed 16; 8000 impressions; 1/7 logical shards; 7 repetitions"}],
    "projectTopicBank":{"path":"/Users/cool/.codex/skill-data/ai-infra-algorithm-prompts/project_topics.txt",
                        "state":"baseline_ready","history":topics,"semanticEvidence":"capacity.md"},
    "promptBank":{"path":"/Users/cool/.codex/visualizations/2026/11/27/01a21d4b-86ba-73a0-b1c4-477d380ae305/prompt_excerpt.txt",
                  "beforeSha256":local["sha256"],"beforeCount":local["txt"],"added":0,
                  "status":"not_archived_no_qualified_candidate_set","semanticEvidence":"dedup.md"},
    "platformHistory":{**platform,"scope":"signed-in account; all AI Infra prompt bodies and matched near-topic cross-domain records"},
    "review":{"author":"root","independent":bool(reviews),"reports":sorted({v["report"] for v in reviews.values()}),
              "verdict":"pending_or_failed","baselineReport":"baseline-review-final.md"},
    "suiteStatus":"failed_acceptance" if stage_counts["rejected_p5_or_p6"]==12 else "pending_acceptance",
}
if (audit/"bank-final.json").exists():
    data["promptBank"].update(json.loads((audit/"bank-final.json").read_text()))
(audit/"acceptance.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
print(dict(stage_counts))
