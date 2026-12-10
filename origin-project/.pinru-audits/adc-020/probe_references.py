# coding: utf-8
import math,time,statistics,json,tracemalloc,sys
from pathlib import Path
P=Path(__file__).parent.parent.parent/'adc-020';sys.path.insert(0,str(P))
from survival.observations import Observation
from survival.timeline import Grid
from survival.training import State
from survival.prediction import predict
# Same-semantics conventional reference for interval observations.
def interval(rates,ends,rows):
 result=0.
 for entry,lo,hi,cause in rows:
  s=1.;p=0.;a=0.
  for b,z in enumerate(ends):
   h=math.fsum(rates[b]);before=max(0.,min(lo,z)-max(entry,a));dt=max(0.,min(hi,z)-max(lo,a))
   s*=math.exp(-h*before)
   if dt:
    p+=s*(-math.expm1(-h*dt))*(rates[b][cause-1]/h if cause else 1.)
    s*=math.exp(-h*dt)
   a=z
  result-=math.log(p)
 return result
# Shared Gamma prior: mean1/variance theta; all members' surviving entry is cohort selection.
def frailty(rates,ends,groups,theta):
 q=1/theta;loss=0.
 for members in groups:
  a0=0.;a1=0.;logh=0.;events=0
  for entry,exit,cause in members:
   left=0.
   for b,right in enumerate(ends):
    h=sum(rates[b]);a0+=max(0.,min(entry,right)-left)*h if entry>left else 0
    a1+=max(0.,min(exit,right)-left)*h if exit>left else 0
    left=right
   if cause:
    b=next(b for b,v in enumerate(ends) if exit<=v);events+=1;logh+=math.log(rates[b][cause-1])
  logl=logh+math.lgamma(q+events)-math.lgamma(q)+q*math.log(q+a0)-(q+events)*math.log(q+a1)
  loss-=logl
 return loss

def measure(f):
 f();times=[]
 for _ in range(5):
  t=time.perf_counter();value=f();times.append(time.perf_counter()-t)
 tracemalloc.start();f();_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
 return dict(seconds=times,median=statistics.median(times),python_peak_bytes=peak,value=value)
ends=list(range(1,33));rates=[[.05,.1,.15] for _ in ends]
rows=[(.25+(i%3)*.1,3.+i%9,15.+i%13,i%4) for i in range(2000)]
groups=[[(.1+(i%5)*.2,10.+(i+j)%20,(i+j)%4) for j in range(4)] for i in range(500)]
out=dict(interval=measure(lambda:interval(rates,ends,rows)),frailty=measure(lambda:frailty(rates,ends,groups,.5)))
for name,x in [('interval',dict(id='interval',entry=.25,exit=10,cause=1,last_clear=3)),('frailty',dict(id='member',entry=.5,exit=10,cause=1,cluster='family'))]:
 try:Observation.parse(x,3);out[name]['baseline_gap']='unexpectedly accepted'
 except ValueError as e:out[name]['baseline_gap']=str(e)
print(json.dumps(out))
