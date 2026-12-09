#!/usr/bin/env python3
import hashlib
import json
import os
import pathlib
import platform
import statistics
import subprocess

ROOT=pathlib.Path(__file__).resolve().parent
PROJECT=pathlib.Path('/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-009')
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def call(mode,n,gap,workers,burst):
    args=[str(ROOT/'bench-f2'),mode,str(n),str(gap),str(workers),str(burst)]
    p=subprocess.run(args,text=True,capture_output=True,timeout=10)
    if p.returncode: raise RuntimeError(f'{args}: exit={p.returncode}\n{p.stdout}\n{p.stderr}')
    return json.loads(p.stdout)
out={'environment':{'platform':platform.platform(),'machine':platform.machine(),
                    'logicalCpus':os.cpu_count(),
                    'compiler':subprocess.check_output(['clang++','--version'],text=True).splitlines()[0],
                    'flags':'-std=c++20 -O2 -pthread -Wall -Wextra -Werror'},
     'sourceSha256':{'queue.hpp':sha(PROJECT/'native/queue.hpp'),
                     'bench-f2.cpp':sha(ROOT/'bench-f2.cpp'),'bench-f2':sha(ROOT/'bench-f2')},
     'measurement':'one fresh process and discarded warmup per mode/gap, then five fresh-process samples; 500 one-shot tasks, 4 workers; CPU is process user+system delta including producer sleep and worker activity; latency is enqueue to successful claim; RSS is full-process high water',
     'cases':[]}
for n,gap,burst in ((500,200,1),(500,2000,1),(1600,2000,16)):
    case={'tasks':n,'gapUs':gap,'workers':4,'burst':burst,'modes':{}}
    for mode in ('busy','cv','hybrid'):
        call(mode,n,gap,4,burst)
        samples=[call(mode,n,gap,4,burst) for _ in range(5)]
        case['modes'][mode]={'samples':samples,
          'medianCpuSeconds':statistics.median(x['cpuSeconds'] for x in samples),
          'medianP99LatencyUs':statistics.median(x['p99LatencyUs'] for x in samples),
          'medianPeakRssBytes':statistics.median(x['peakRssBytes'] for x in samples)}
    out['cases'].append(case)
    print(json.dumps({'gapUs':gap,'burst':burst,'summary':{m:{'cpuSeconds':v['medianCpuSeconds'],
       'p99LatencyUs':v['medianP99LatencyUs'],'rssBytes':v['medianPeakRssBytes']}
       for m,v in case['modes'].items()}}),flush=True)
(ROOT/'f2-matrix.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
