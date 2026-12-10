# coding: utf-8
from pathlib import Path
P=Path(__file__).parent.parent.parent/'adc-020'
def write(n,s):
 p=P/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s.lstrip())
write('survival/__init__.py','')
write('survival/observations.py','''
from dataclasses import dataclass
import math
@dataclass(frozen=True)
class Observation:
    id: str
    entry: float
    exit: float
    cause: int
    weight: float = 1.0
    revision: int = 0
    @staticmethod
    def parse(x, causes):
        if set(x) - {'id','entry','exit','cause','weight','revision'}:
            raise ValueError('unsupported observation fields')
        o = Observation(**x)
        if not isinstance(o.id,str) or not o.id or type(o.cause) is not int or not 0 <= o.cause <= causes:
            raise ValueError('identity or cause')
        if type(o.revision) is not int or o.revision < 0:
            raise ValueError('revision')
        if any(type(v) not in (int,float) or not math.isfinite(v) for v in (o.entry,o.exit,o.weight)):
            raise ValueError('finite observation required')
        if not 0 <= o.entry < o.exit or o.weight <= 0:
            raise ValueError('observation bounds')
        return o

class Cohort:
    """Owns the currently published revision of each subject."""
    def __init__(self, causes):
        self.causes=causes; self._rows={}
    def publish(self, rows):
        proposed=dict(self._rows)
        for row in rows:
            o=Observation.parse(row,self.causes)
            old=proposed.get(o.id)
            if old and o.revision < old.revision: raise ValueError('stale revision')
            if old and o.revision == old.revision and old != o: raise ValueError('revision conflict')
            proposed[o.id]=o
        self._rows=proposed
    def snapshot(self):
        return tuple(self._rows[k] for k in sorted(self._rows))
''')
write('survival/stream.py','''
import json
class RecordStream:
    """NDJSON UTF-8 ingress. Complete records publish atomically; errors are terminal."""
    def __init__(self, cohort, max_record=1048576):
        self.cohort=cohort; self.max_record=max_record; self._pending=bytearray(); self.closed=False; self.failed=False
    def feed(self, block):
        if self.closed or self.failed: raise ValueError('stream unavailable')
        count=0
        try:
            start=0
            while start < len(block):
                end=block.find(b'\\n',start)
                stop=len(block) if end < 0 else end
                if len(self._pending)+stop-start > self.max_record: raise ValueError('record too long')
                self._pending.extend(block[start:stop]); start=stop+1
                if end >= 0:
                    if not self._pending: raise ValueError('empty record')
                    obj=json.loads(self._pending.decode('utf8'),parse_constant=lambda s: (_ for _ in ()).throw(ValueError('nonfinite JSON')))
                    if not isinstance(obj,dict): raise ValueError('record object required')
                    self.cohort.publish([obj]); self._pending.clear(); count+=1
            return count
        except Exception:
            self.failed=True; raise
    def finish(self):
        if self.failed or self.closed: raise ValueError('stream unavailable')
        self.closed=True
        if self._pending: raise ValueError('truncated record: newline required')
''')
write('survival/timeline.py','''
from dataclasses import dataclass
from bisect import bisect_left
import math
@dataclass(frozen=True)
class Grid:
    ends: tuple
    def __post_init__(self):
        if not self.ends or any(not math.isfinite(t) or t<=0 for t in self.ends) or any(a>=b for a,b in zip(self.ends,self.ends[1:])):
            raise ValueError('strict positive finite grid')
    def duration(self, entry, exit):
        if not 0 <= entry < exit <= self.ends[-1]: raise ValueError('outside grid')
        left=0.0; result=[]
        for right in self.ends:
            result.append(max(0.0,min(exit,right)-max(entry,left))); left=right
        return tuple(result)
    def compile(self, observations):
        return tuple((o,self.duration(o.entry,o.exit),bisect_left(self.ends,o.exit)) for o in observations)
''')
write('survival/objective.py','''
import math
from dataclasses import dataclass
@dataclass(frozen=True)
class Contribution:
    loss: float
    gradient: tuple
    mass: float
    identities: tuple

def evaluate(compiled, log_rates):
    j=len(log_rates); k=len(log_rates[0])
    if not j or not k or any(len(row)!=k for row in log_rates): raise ValueError('rate shape')
    rates=[[math.exp(x) for x in row] for row in log_rates]
    if any(not math.isfinite(x) or x<=0 for row in rates for x in row): raise ValueError('unrepresentable rates')
    terms=[]; parts=[[[] for _ in range(k)] for _ in range(j)]; masses=[]; ids=[]
    for o,exposure,event_bin in compiled:
        if len(exposure)!=j: raise ValueError('grid mismatch')
        hazard=math.fsum(exposure[b]*math.fsum(rates[b]) for b in range(j))
        terms.append(o.weight*(hazard-(log_rates[event_bin][o.cause-1] if o.cause else 0)))
        for b in range(j):
            for c in range(k):
                parts[b][c].append(o.weight*(exposure[b]*rates[b][c]-(1 if o.cause==c+1 and b==event_bin else 0)))
        masses.append(o.weight);ids.append(o.id)
    return Contribution(math.fsum(terms),tuple(tuple(math.fsum(x) for x in row) for row in parts),math.fsum(masses),tuple(ids))
''')
write('survival/training.py','''
import math, json, hashlib
from dataclasses import dataclass
from concurrent.futures import ProcessPoolExecutor
from .objective import evaluate
@dataclass(frozen=True)
class State:
    log_rates: tuple
    velocity: tuple
    step: int=0
    def __post_init__(self):
        if not self.log_rates or not self.log_rates[0] or len(self.log_rates)!=len(self.velocity): raise ValueError('state shape')
        k=len(self.log_rates[0])
        if any(len(r)!=k for r in self.log_rates+self.velocity): raise ValueError('state shape')
        if type(self.step) is not int or self.step < 0: raise ValueError('step')
        if any(not math.isfinite(v) for r in self.log_rates+self.velocity for v in r): raise ValueError('finite state')
    @property
    def fingerprint(self):
        return hashlib.sha256(json.dumps([self.log_rates,self.velocity,self.step],separators=(',',':')).encode()).hexdigest()

def train_step(state, grid, observations, workers=1, lr=0.01, momentum=0.8):
    if workers<1 or lr<=0 or not math.isfinite(lr) or not 0<=momentum<1: raise ValueError('optimizer configuration')
    if len({o.id for o in observations})!=len(observations): raise ValueError('duplicate subjects')
    compiled=grid.compile(observations)
    chunks=[compiled[i::workers] for i in range(workers)]
    if workers==1: results=[evaluate(chunks[0],state.log_rates)]
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            results=list(pool.map(evaluate,chunks,[state.log_rates]*workers))
    mass=math.fsum(r.mass for r in results)
    if mass<=0: raise ValueError('empty training cohort')
    j=len(state.log_rates); k=len(state.log_rates[0])
    grad=tuple(tuple(math.fsum(r.gradient[b][c] for r in results)/mass for c in range(k)) for b in range(j))
    velocity=tuple(tuple(momentum*state.velocity[b][c]+grad[b][c] for c in range(k)) for b in range(j))
    rates=tuple(tuple(state.log_rates[b][c]-lr*velocity[b][c] for c in range(k)) for b in range(j))
    new=State(rates,velocity,state.step+1)
    return new,dict(loss=math.fsum(r.loss for r in results)/mass,mass=mass,subjects=sum(len(r.identities) for r in results),source=state.fingerprint)
''')
write('survival/prediction.py','''
import math

def predict(state, grid, start, stop):
    """Joint probabilities conditional on no event at start."""
    duration=grid.duration(start,stop)
    k=len(state.log_rates[0]); cumulative=[0.0]*k; survival=1.0
    for b,dt in enumerate(duration):
        rates=[math.exp(x) for x in state.log_rates[b]]
        total=math.fsum(rates)
        if not math.isfinite(total) or total<=0: raise ValueError('unrepresentable rates')
        event_mass=survival*(-math.expm1(-total*dt))
        for c in range(k): cumulative[c]+=event_mass*(rates[c]/total)
        survival*=math.exp(-total*dt)
    return dict(survival=survival,incidence=cumulative,model=state.fingerprint,start=start,stop=stop)
''')
write('survival/diagnostics.py','''
import math

def exposure_report(grid, observations, causes):
    compiled=grid.compile(observations)
    exposures=[math.fsum(o.weight*dt[b] for o,dt,_ in compiled) for b in range(len(grid.ends))]
    events=[[math.fsum(o.weight for o,_,eb in compiled if eb==b and o.cause==c+1) for c in range(causes)] for b in range(len(grid.ends))]
    mle=[[n/e if e else None for n in ns] for e,ns in zip(exposures,events)]
    return dict(exposure=exposures,events=events,rate_mle=mle,subjects=len(compiled),censored=sum(o.cause==0 for o,_,_ in compiled))
''')
write('survival/checkpoint.py','''
import json, hashlib, os, tempfile
from .training import State
from .timeline import Grid

def save(path,state,grid):
    payload=dict(version=1,ends=grid.ends,log_rates=state.log_rates,velocity=state.velocity,step=state.step)
    canonical=json.dumps(payload,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    envelope=dict(payload=payload,sha256=hashlib.sha256(canonical).hexdigest())
    folder=os.path.dirname(os.path.abspath(path))
    fd,tmp=tempfile.mkstemp(dir=folder,prefix='.checkpoint-')
    try:
        with os.fdopen(fd,'w') as f:
            json.dump(envelope,f,allow_nan=False);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def load(path):
    with open(path) as f: envelope=json.load(f)
    p=envelope['payload']
    canonical=json.dumps(p,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    if hashlib.sha256(canonical).hexdigest()!=envelope['sha256'] or p['version']!=1: raise ValueError('checkpoint integrity/version')
    return State(tuple(map(tuple,p['log_rates'])),tuple(map(tuple,p['velocity'])),p['step']),Grid(tuple(p['ends']))
''')
write('survival/__main__.py','''
import argparse,json,math
from .observations import Cohort
from .stream import RecordStream
from .timeline import Grid
from .training import State,train_step
from .prediction import predict
from .diagnostics import exposure_report
from .checkpoint import save,load

def main():
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--ends',default='1,2,4,8');p.add_argument('--causes',type=int,default=2);p.add_argument('--workers',type=int,default=1);p.add_argument('--steps',type=int,default=3);p.add_argument('--checkpoint');a=p.parse_args()
    cohort=Cohort(a.causes);stream=RecordStream(cohort)
    with open(a.input,'rb') as f:
        for block in iter(lambda:f.read(8192),b''):stream.feed(block)
    stream.finish();grid=Grid(tuple(map(float,a.ends.split(',')))); rows=cohort.snapshot()
    state=State(tuple((math.log(0.1),)*a.causes for _ in grid.ends),tuple((0.0,)*a.causes for _ in grid.ends))
    history=[]
    for _ in range(a.steps):state,r=train_step(state,grid,rows,a.workers);history.append(r)
    if a.checkpoint:
        save(a.checkpoint,state,grid);restored,g=load(a.checkpoint)
        if restored!=state or g!=grid:raise RuntimeError('checkpoint mismatch')
    print(json.dumps(dict(history=history,prediction=predict(state,grid,0,grid.ends[-1]),diagnostics=exposure_report(grid,rows,a.causes)),allow_nan=False))
if __name__=='__main__':main()
''')
write('data/demo.jsonl','''
{"id":"a","entry":0,"exit":1,"cause":1}
{"id":"b","entry":0.5,"exit":3,"cause":2,"weight":2}
{"id":"c","entry":1,"exit":6,"cause":0}
{"id":"d","entry":2,"exit":8,"cause":1}
''')
write('Makefile','''
PYTHON ?= python3
.PHONY: check demo bench
check:
	$(PYTHON) -m compileall -q survival tests
	$(PYTHON) -m unittest discover -s tests -v
demo:
	$(PYTHON) -m survival data/demo.jsonl --workers 2 --checkpoint /tmp/adc020-demo.json
bench:
	$(PYTHON) benchmarks/baseline.py
''')
write('.gitignore','__pycache__/\n*.pyc\n')
write('tests/test_pipeline.py','''
import unittest,math,json,tempfile,os,random
from survival.observations import Observation,Cohort
from survival.stream import RecordStream
from survival.timeline import Grid
from survival.objective import evaluate
from survival.training import State,train_step
from survival.prediction import predict
from survival.diagnostics import exposure_report
from survival.checkpoint import save,load
class Pipeline(unittest.TestCase):
    def setUp(self):
        self.g=Grid((1.,3.,8.));self.s=State(((math.log(.2),math.log(.3)),)*3,((0.,0.),)*3)
        self.rows=(Observation('x',.5,2,1),Observation('y',1,5,0,2),Observation('z',0,3,2))
    def test_analytic_likelihood(self):
        r=evaluate(self.g.compile(self.rows),self.s.log_rates)
        self.assertAlmostEqual(r.loss,.5*(1.5+8+3)-math.log(.2)-math.log(.3))
    def test_gradient_difference(self):
        r=evaluate(self.g.compile(self.rows),self.s.log_rates);h=1e-5
        for b in range(3):
            for c in range(2):
                m=[list(x) for x in self.s.log_rates];m[b][c]+=h
                plus=evaluate(self.g.compile(self.rows),m).loss;m[b][c]-=2*h
                minus=evaluate(self.g.compile(self.rows),m).loss
                self.assertAlmostEqual((plus-minus)/(2*h),r.gradient[b][c],places=8)
    def test_joint_incidence(self):
        p=predict(self.s,self.g,.5,5)
        self.assertAlmostEqual(p['survival'],math.exp(-.5*4.5))
        self.assertAlmostEqual(p['incidence'][0],.4*(1-p['survival']))
        self.assertAlmostEqual(sum(p['incidence'])+p['survival'],1)
    def test_tiny_mass(self):
        s=State(((-40.,-40.),)*3,((0.,0.),)*3)
        p=predict(s,self.g,0,1)
        self.assertGreater(p['incidence'][0],0)
    def test_parallel_equivalence(self):
        a,ra=train_step(self.s,self.g,self.rows,1)
        b,rb=train_step(self.s,self.g,self.rows,4)
        self.assertEqual(a,b);self.assertEqual(ra,rb)
    def test_stream_cuts_and_truncation(self):
        raw=(json.dumps(dict(id='中文',entry=.1,exit=2,cause=1),ensure_ascii=False)+'\\n').encode()
        for cut in range(len(raw)+1):
            c=Cohort(2);p=RecordStream(c);p.feed(raw[:cut]);p.feed(b'');p.feed(raw[cut:]);p.finish();self.assertEqual(c.snapshot()[0].id,'中文')
        c=Cohort(2);p=RecordStream(c);p.feed(raw[:-1])
        with self.assertRaises(ValueError):p.finish()
        self.assertEqual(c.snapshot(),())
    def test_cohort_atomic_conflict(self):
        c=Cohort(2);x=dict(id='x',entry=0,exit=1,cause=0);c.publish([x])
        with self.assertRaises(ValueError):c.publish([dict(x,id='new'),dict(x,cause=1)])
        self.assertEqual(len(c.snapshot()),1)
    def test_diagnostics(self):
        r=exposure_report(self.g,self.rows,2)
        self.assertEqual(r['exposure'],[1.5,7.,4.]);self.assertEqual(r['events'],[[0.,0.],[1.,1.],[0.,0.]])
    def test_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            p=os.path.join(d,'model.json');save(p,self.s,self.g);self.assertEqual(load(p),(self.s,self.g))
            x=json.load(open(p));x['payload']['step']=2
            with open(p,'w') as f:json.dump(x,f)
            with self.assertRaises(ValueError):load(p)
    def test_reject_invalid(self):
        for x in [dict(id='x',entry=0,exit=1,cause=True),dict(id='x',entry=1,exit=0,cause=1),dict(id='x',entry=0,exit=float('nan'),cause=1)]:
            with self.assertRaises(ValueError):Observation.parse(x,2)
''')
write('benchmarks/baseline.py','''
import sys,os,time,math,json,statistics,random,tracemalloc,platform
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
from survival.observations import Observation
from survival.timeline import Grid
from survival.training import State,train_step
from survival.prediction import predict
r=random.Random(17);g=Grid(tuple(float(i) for i in range(1,33)))
rows=tuple(Observation(str(i),r.random()*8,9+r.random()*22,i%4) for i in range(2000))
s=State(((-3.,-4.,-5.),)*32,((0.,0.,0.),)*32)
times=[]
for rep in range(6):
 t=time.perf_counter();out,report=train_step(s,g,rows);dt=time.perf_counter()-t
 if rep:times.append(dt)
tracemalloc.start();out,report=train_step(s,g,rows);current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
print(json.dumps(dict(python=sys.version,platform=platform.platform(),seed=17,subjects=2000,bins=32,causes=3,seconds=times,median=statistics.median(times),python_peak_bytes=peak,loss=report['loss'],probability_mass=sum(predict(out,g,0,32)['incidence'])+predict(out,g,0,32)['survival'])))
''')
write('README.md','''
# 竞争风险生存训练台 · adc-020
Python 3.9+，仅标准库，CPU本机及真实多进程训练。

```sh
make check
make demo
make bench
```

记录为 UTF-8 NDJSON，每行一名观察对象：id、entry、exit、cause（0为右删失，1..K为互斥原因）、weight（默认1）、revision（默认0）。每条记录以换行结束。完整记录才发布；同身份更高修订替换旧观察；冲突拒收。
时间段是 (前端点,后端点]；恰落分界的事件属于左段。入组以前不计暴露，观察到退出时终止。模型参数是每段每原因的对数发生强度。似然以无事件生存到退出、并在已知事件退出时发生该原因解释观察；训练按观察权重平均。预测条件为起始时刻仍无事件；各原因共享生存量，生存加全部累计发生概率为1。

职责与所有权：observations 的不可变观察及 Cohort 发布版本；stream 持有尚未完成记录；timeline 负责时间域及暴露编译；objective 产生不可变似然贡献；training 持有不可变模型/动量与步号并由父进程完成一次更新；prediction 计算联合概率；diagnostics 负责风险暴露/事件量及MLE；checkpoint 负责完整训练状态和时间口径的校验恢复。CLI把这些能力连成同一链路。各模块只通过返回值/公开方法交接，无共享可变模型。

当前支持精确事件、右删失、延迟入组、固定段强度及已知事件原因。不会把检查区间、重复发作、多状态转移或随访选择机制当作精确事件。研究扩展应保持既有契约兼容。
输入数据为本项目合成观察，无现实个体数据。项目源码为本次原创，采用 MIT 许可。模型背景参见 lifelines 的 PiecewiseExponentialFitter / AalenJohansenFitter 文档；未复制其代码。
''')
write('LICENSE','''
MIT License
Copyright (c) 2026 adc-020 contributors
Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files, to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies, subject to inclusion of this notice.
THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED.
''')
print(P)
