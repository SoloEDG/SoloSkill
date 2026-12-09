#!/usr/bin/env python3
import hashlib,json,os,pathlib,platform,statistics,subprocess
ROOT=pathlib.Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def call(mode,shape,n,workers,work):
 args=[str(ROOT/'bench-g1-dag'),mode,shape,str(n),str(workers),str(work)]
 p=subprocess.run(args,text=True,capture_output=True,timeout=20)
 if p.returncode:raise RuntimeError(f'{args}: {p.returncode} {p.stdout} {p.stderr}')
 return json.loads(p.stdout)
out={'environment':{'platform':platform.platform(),'machine':platform.machine(),'logicalCpus':os.cpu_count(),
 'compiler':subprocess.check_output(['clang++','--version'],text=True).splitlines()[0],
 'flags':'-std=c++20 -O2 -pthread -Wall -Wextra -Werror'},
 'sourceSha256':{'bench-g1-dag.cpp':sha(ROOT/'bench-g1-dag.cpp'),'bench-g1-dag':sha(ROOT/'bench-g1-dag')},
 'measurement':'each fresh process includes thread creation, DAG reference and graph construction occur before timed region; checksum comparison after timing, RSS includes all graph and result buffers; one warmup and five samples per configuration',
 'cases':[]}
for shape in ('chain','tree','layered'):
 for work in (0,64):
  n=98304 if shape=='layered' else 100000
  case={'shape':shape,'tasks':n,'workers':4,'work':work,'modes':{}}
  for mode in ('mutex','mutex-batch'):
   call(mode,shape,n,4,work)
   samples=[call(mode,shape,n,4,work) for _ in range(5)]
   case['modes'][mode]={'samples':samples,
    'medianTasksPerSecond':statistics.median(s['tasksPerSecond'] for s in samples),
    'medianPeakRssBytes':statistics.median(s['peakRssBytes'] for s in samples)}
  out['cases'].append(case)
  print(json.dumps({'shape':shape,'work':work,'summary':{m:{'tasksPerSecond':v['medianTasksPerSecond'],
   'rssBytes':v['medianPeakRssBytes']} for m,v in case['modes'].items()}}),flush=True)
(ROOT/'g1-dag-matrix.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
