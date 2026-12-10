"""After completed final tracks, run the independent checks against their work trees."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import time

audit=Path(__file__).resolve().parent


def verify(case):
    case_dir=audit/"p6-final"/case
    meta_path=case_dir/"meta.json"
    while True:
        if meta_path.exists():
            try:
                meta=json.loads(meta_path.read_text())
            except json.JSONDecodeError:
                pass
            else:
                if meta.get("end") is not None:
                    break
        time.sleep(15)
    cwd=meta["workspace"]
    env=dict(os.environ,PYTHONPATH=cwd,PYTHONDONTWRITEBYTECODE="1")
    status={}
    checks=[("probe",[sys.executable,str(audit/"review-statistics-solution-probe.py"),case]),
            ("extreme",[sys.executable,str(audit/"review-statistics-extreme.py"),case]),
            ("bench",["make",{"gen-04":"bench","gen-06":"bench-pairs","feature-05":"bench-durations"}[case]])]
    for channel,command in checks:
        with (audit/f"review-final-statistics-{case}-{channel}.log").open("w") as output:
            result=subprocess.run(command,cwd=cwd,env=env,stdout=output,stderr=subprocess.STDOUT)
        status[channel]=result.returncode
    print(json.dumps({"case":case,"solverExit":meta.get("exit"),"verificationExits":status}),flush=True)


if __name__=="__main__":
    cases=sys.argv[1:] or ["gen-04","gen-06","feature-05"]
    with ThreadPoolExecutor(max_workers=len(cases)) as pool:
        list(pool.map(verify,cases))
