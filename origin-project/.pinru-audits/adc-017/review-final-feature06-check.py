"""Independently compare the final solution's window classifier with brute force."""
import json
import os
from pathlib import Path
import subprocess

AUDIT = Path(__file__).resolve().parent
meta = json.loads((AUDIT/"p6-final/feature-06/meta.json").read_text())
probe = """
import random
import runpy
import sys
from alignlab.windows import restore
brute = runpy.run_path(sys.argv[1])["brute_clock"]
rng = random.Random(1706)
counts = {"accepted":0,"ambiguous":0,"impossible":0}
for i in range(3000):
    start=rng.randrange(-5,6)
    end=start+rng.randrange(1,15)
    period=rng.randrange(1,7)
    window=rng.randrange(1,6)
    amount=rng.randrange(5)
    ticks=sorted(rng.choices(range(start,end),k=amount))
    counters=[n%period for n in ticks]
    if i%4==0:
        counters=[rng.randrange(period) for _ in counters]
    distances=[b-a for a,b in zip([start,*ticks],[*ticks,end])]
    intervals=[(max(0,g-rng.randrange(4)),g+rng.randrange(4)) for g in distances]
    values=[rng.randrange(-3,4) for _ in counters]
    segment={"start":start,"end":end,"period":period,"window":window,
        "observations":[{"counter":counter,"values":[val]} for counter,val in zip(counters,values)],
        "gaps":[list(x) for x in intervals]}
    _, expected = brute((period,start,end,window,counters,intervals,values))
    try:
        frames,indexes=restore(segment)
    except ValueError as error:
        text=str(error)
        if expected[0]=="impossible":
            assert "矛盾" in text or "contrad" in text, (expected,text)
            counts["impossible"]+=1
        elif expected[0]=="ambiguous":
            assert f"uncertain window {expected[1]}:" in text, (expected,text)
            counts["ambiguous"]+=1
        else:
            raise
    else:
        assert list(zip(indexes,[row[0] for row in frames])) == expected, (segment, expected, frames,indexes)
        counts["accepted"]+=1
print(counts)
"""
env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
subprocess.run(["python3","-",str(AUDIT/"review-parser-probe.py")],input=probe,text=True,
               cwd=meta["workspace"],env=env,check=True)
subprocess.run(["make","bench-windows"],cwd=meta["workspace"],env=env,check=True)
