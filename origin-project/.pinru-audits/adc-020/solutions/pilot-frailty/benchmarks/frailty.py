"""Specified preloaded pure-likelihood workload; no compilation in timer."""
import os
import sys
import math
import time
import statistics
import json
import platform
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
from survival.observations import Observation
from survival.timeline import Grid
from survival.frailty import assemble, compile_groups, evaluate_groups

grid = Grid(tuple(range(1,33)))
logs = ((math.log(.05),math.log(.1),math.log(.15)),)*32
rows = tuple(Observation(str(j),.1+(i%5)*.2,10+(i+j)%20,(i+j)%4,
                         group=str(i),roster=('0','1','2','3'))
             for i in range(500) for j in range(4))
compiled = compile_groups(grid,assemble((rows,),3),3)
times = []
for _ in range(5):
    start = time.perf_counter()
    result = evaluate_groups(compiled,logs,.5,gradient=False)
    times.append(time.perf_counter()-start)
median = statistics.median(times)
print(json.dumps(dict(python=sys.version,platform=platform.platform(),groups=500,
                      members=4,bins=32,causes=3,seconds=times,median_seconds=median,
                      limit_seconds=.035,passed=median<=.035,loss=result.loss)))
if median > .035:
    raise SystemExit('pure likelihood exceeds 35ms')
