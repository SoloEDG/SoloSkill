"""Run isolated complete solver sessions, and retain their raw records."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import time

audit = Path(__file__).resolve().parent
prompt = audit / "adc-016_提示词_1210.md"
whole_hash = hashlib.sha256(prompt.read_bytes()).hexdigest()
manifest = json.loads((audit/"manifest.json").read_text())
codex = shutil.which("codex")
cases = {f"{'gen' if i<6 else 'feature'}-{i%6+1:02}":line
         for i,line in enumerate(re.findall(r"^\d+\. 【困难】(.+)$",prompt.read_text(),re.M))}
assert len(cases)==12 and codex

def solve(item):
    name, text = item
    result = audit / "p6" / name
    result.mkdir(parents=True, exist_ok=True)
    work = result / "workspace"
    work.mkdir()
    with tarfile.open(audit/"baseline.tar.gz") as archive:
        for member in archive.getmembers():
            assert member.isfile() and Path(member.name).parts[0] not in ("/","..")
            archive.extract(member,work)
    assert {f:hashlib.sha256((work/f).read_bytes()).hexdigest() for f in manifest["files"]} == manifest["files"]

    command=[codex,"exec","--json","--ephemeral","--skip-git-repo-check",
             "--sandbox","workspace-write","-C",str(work),
             "--output-last-message",str(result/"final.md"),"-"]
    message = ("请在当前独立工程副本中完整实现下面的需求，运行正常入口和可信的功能、边界、"
               "性能或资源验证。只修改本工程副本，使用自然高效的工作方式，可以批量读取、编辑和测试。\n\n"+text+"\n")
    (result/"prompt.txt").write_text(message)
    meta={"baselineSha256":manifest["snapshotSha256"],"promptDocumentSha256":whole_hash,
          "promptBodySha256":hashlib.sha256(text.encode()).hexdigest(),"started":time.time(),"command":command}
    (result/"meta.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2))
    env = dict(os.environ)
    # A solver uses its own session; avoid inheriting the desktop parent-thread marker.
    env.pop("CODEX_THREAD_ID",None)
    with (result/"trace.jsonl").open("w") as trace,(result/"stderr.log").open("w") as stderr:
        completed=subprocess.run(command,input=message,text=True,cwd=work,env=env,
                                 stdout=trace,stderr=stderr)
    meta.update({"finished":time.time(),"exit":completed.returncode})
    (result/"meta.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2))
    print(name,completed.returncode,flush=True)

if __name__=="__main__":
    selection=sys.argv[1:] or list(cases)
    with ThreadPoolExecutor(max_workers=3) as pool:
        for _ in pool.map(solve,[(name,cases[name]) for name in selection]):
            pass
