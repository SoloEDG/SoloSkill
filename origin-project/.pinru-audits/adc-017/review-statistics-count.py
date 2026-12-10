"""Verify exact prompt binding and enumerate one row per returned command."""
import argparse
import hashlib
import json
from pathlib import Path

audit=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument("wave",choices=("p6","p6-final"))
parser.add_argument("case",nargs="*",default=["gen-04","gen-06","feature-05"])
parser.add_argument("--detail",action="store_true")
args=parser.parse_args()
baseline=json.loads((audit/"manifest.json").read_text())["snapshotSha256"]
for case in args.case:
    directory=audit/args.wave/case
    if not directory.exists():
        print(json.dumps({"case":case,"started":False}))
        continue
    metadata=json.loads((directory/"meta.json").read_text())
    actual_prompt=(directory/"prompt.txt").read_text().split("\n\n",1)[1].strip()
    assert metadata["baselineSha256"]==baseline
    assert metadata["promptBodySha256"]==hashlib.sha256(actual_prompt.encode()).hexdigest()
    assert actual_prompt==Path(metadata["promptSource"]).read_text().strip()
    active={}
    returned={}
    completed=False
    fallback=False
    for line in (directory/"trace.jsonl").read_text().splitlines():
        try:
            entry=json.loads(line)
        except json.JSONDecodeError:
            continue
        item=entry.get("item",{})
        kind=entry["type"]
        if kind=="turn.completed":
            completed=True
        if kind=="item.completed" and item.get("type")=="error":
            fallback |= "fallback metadata" in item.get("message","")
        if item.get("type") not in ("command_execution","file_change"):
            continue
        if kind=="item.started":
            assert item["id"] not in active
            active[item["id"]]=item
        if kind=="item.completed":
            assert item["id"] in active and item["id"] not in returned
            returned[item["id"]]=item
    matched={"case":case,"completed":completed,"exit":metadata.get("exit"),
             "promptBodySha256":metadata["promptBodySha256"],"returnedUnique":len(returned),
             "pendingToolIds":[key for key in active if key not in returned],
             "modelMetadataFallback":fallback,"returnedIds":list(returned),
             "returnedToolTypes":{key:item["type"] for key,item in returned.items()}}
    if args.detail:
        matched["tools"]=[
            {"id":key,"type":item["type"],"exit":item.get("exit_code"),
             "command":item.get("command","")[:180].replace("\n"," "),
             "changes":item.get("changes",[]), "status":item.get("status"),
             "outputChars":len(item.get("aggregated_output",""))}
            for key,item in returned.items()]
    print(json.dumps(matched,ensure_ascii=False))
