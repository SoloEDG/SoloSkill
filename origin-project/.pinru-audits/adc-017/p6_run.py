"""Run isolated, uncoached solvers from the immutable engineering snapshot."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time

audit=Path(__file__).resolve().parent
manifest=json.loads((audit/"manifest.json").read_text())
codex=shutil.which("codex")
assert codex
def digest(data):
    return hashlib.sha256(data).hexdigest()

def solve(identifier):
    current = os.getenv("ADC017_FINAL_TRIAL") == "yes"
    choices = (audit/"final-drafts",) if current else (audit/"drafts",audit/"parser-drafts",audit/"stats-drafts")
    matches=[where/(identifier+suffix) for where in choices for suffix in (".txt",".md") if (where/(identifier+suffix)).is_file()]
    if len(matches)!=1:
        raise ValueError(f"ambiguous or missing prompt {identifier}")
    source=matches[0]
    case=audit/("p6-final" if current else "p6")/identifier
    case.mkdir(parents=True)
    work=Path(tempfile.mkdtemp(prefix=f"adc017-{identifier}-"))
    with tarfile.open(audit/"baseline.tar.gz") as archive:
        for member in archive.getmembers():
            assert member.isfile() and not Path(member.name).is_absolute() and ".." not in Path(member.name).parts
            archive.extract(member,work)
    assert {rel:digest((work/rel).read_bytes()) for rel in manifest["files"]}==manifest["files"]
    body=source.read_text(encoding="utf-8").strip()
    instruction=("请在当前独立基线中完成下面的用户需求。使用自然高效的方式，"
                 "可以合并独立读写和测试。通过正常入口验证交付功能、约束和预算。\n\n"+body+"\n")
    (case/"prompt.txt").write_text(instruction,encoding="utf-8")
    meta={"baselineSha256":manifest["snapshotSha256"],"promptBodySha256":digest(body.encode()),
          "promptSource":str(source),"workspace":str(work),"start":time.time()}
    command=[codex,"exec","--json","--ephemeral","--skip-git-repo-check","--sandbox","workspace-write",
             "-C",str(work),"--output-last-message",str(case/"final.md"),"-"]
    meta["command"]=command
    (case/"meta.json").write_text(json.dumps(meta,indent=2))
    env=dict(os.environ)
    env.pop("CODEX_THREAD_ID",None)
    print(f"start {identifier}",flush=True)
    with (case/"trace.jsonl").open("w") as trace,(case/"stderr.log").open("w") as stderr:
        result=subprocess.run(command,input=instruction,cwd=work,env=env,stdout=trace,stderr=stderr,text=True)
    meta.update(exit=result.returncode,end=time.time())
    (case/"meta.json").write_text(json.dumps(meta,indent=2))
    print(f"finish {identifier} {result.returncode}",flush=True)


if __name__=="__main__":
    with ThreadPoolExecutor(max_workers=min(6,len(sys.argv)-1)) as pool:
        for _ in pool.map(solve,sys.argv[1:]):
            pass
