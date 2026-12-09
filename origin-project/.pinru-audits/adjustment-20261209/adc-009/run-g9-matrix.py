#!/usr/bin/env python3
"""Fresh-process, same-semantics reference/challenger measurements."""
import hashlib
import json
import os
import pathlib
import platform
import statistics
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
PROJECT = pathlib.Path('/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-009')
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def run(*args):
    p = subprocess.run(args, cwd=ROOT, text=True, capture_output=True, timeout=30)
    if p.returncode:
        raise RuntimeError(f'{args}: exit={p.returncode}\n{p.stdout}\n{p.stderr}')
    return json.loads(p.stdout)

cases = [(200000, 4, 4, 0, 1024), (200000, 4, 4, 64, 1024),
         (1000000, 1, 4, 0, 1024), (1000000, 4, 4, 0, 1024),
         (1000000, 8, 4, 0, 1024), (1000000, 4, 8, 0, 1024),
         (1000000, 4, 4, 64, 1024),
         (1000000, 4, 4, 0, 1000000), (1000000, 4, 4, 64, 1000000)]
out = {'environment': {'platform': platform.platform(),
                       'machine': platform.machine(),
                       'logicalCpus': os.cpu_count(),
                       'compiler': subprocess.check_output(['clang++','--version'], text=True).splitlines()[0],
                       'flags': '-std=c++20 -O2 -pthread -Wall -Wextra -Werror'},
       'sourceSha256': {'queue.hpp': sha(PROJECT/'native/queue.hpp'),
                        'bench-g9.cpp': sha(ROOT/'bench-g9.cpp'),
                        'bench-g9': sha(ROOT/'bench-g9')},
       'measurement': 'fresh process per sample, 1 discarded warmup, 5 samples per mode/case; timing includes producer and consumer threads and exact-once atomics, but final checksum scan is after timing; RSS is full-process high water',
       'cases': []}
for n,p,c,w,capacity in cases:
    row={'tasks':n,'capacity':capacity,'producers':p,'consumers':c,'work':w,'modes':{}}
    for mode in ('mutex','mutex-batch','sharded'):
        args=[str(ROOT/'bench-g9'),mode,str(n),str(p),str(c),str(w),str(capacity)]
        run(*args)
        samples=[run(*args) for _ in range(5)]
        row['modes'][mode]={'samples':samples,
                            'medianTasksPerSecond':statistics.median(x['tasksPerSecond'] for x in samples),
                            'medianPeakRssBytes':statistics.median(x['peakRssBytes'] for x in samples)}
    out['cases'].append(row)
    print(json.dumps({'case': [n,p,c,w,capacity],
                      'mutex':row['modes']['mutex']['medianTasksPerSecond'],
                      'mutexBatch':row['modes']['mutex-batch']['medianTasksPerSecond'],
                      'sharded':row['modes']['sharded']['medianTasksPerSecond'],
                      'shardedVsStrongSimple':row['modes']['sharded']['medianTasksPerSecond']/max(row['modes']['mutex']['medianTasksPerSecond'],row['modes']['mutex-batch']['medianTasksPerSecond'])}), flush=True)
(ROOT/'g9-matrix.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
