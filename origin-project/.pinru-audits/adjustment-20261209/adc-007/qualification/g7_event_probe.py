"""Isolated two-stage interleaved forward/backward numerical reference."""
import argparse
import json
import math
import statistics
import sys
import time
import tracemalloc

sys.path.insert(0,'/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-007/native')
from training import initialize, samples, train_step


def interleaved(p, data, microbatch, lr=.03):
    d,h=p['inputs'],p['hidden'];w=p['values'];n=len(data)
    chunks=[data[i:i+microbatch] for i in range(0,n,microbatch)]
    grad=[0.]*len(w);outputs=[None]*n;loss=0.;events=[];pending=None;max_pending=0
    def stage0_forward(chunk):
        return [[math.tanh(sum(w[j*d+k]*x[k] for k in range(d))+w[d*h+j]) for j in range(h)] for _,x,_ in chunk]
    def finish_stage1_and_backward(index,chunk,activations):
        nonlocal loss
        start=index*microbatch
        for local,((identity,x,target),a) in enumerate(zip(chunk,activations)):
            pred=sum(w[d*h+h+j]*a[j] for j in range(h))+w[-1]
            outputs[start+local]=pred
            residual=pred-target;loss+=residual*residual/n
            dy=2*residual/n;grad[-1]+=dy
            for j in range(h):
                grad[d*h+h+j]+=dy*a[j]
        events.append({'event':'F1+B1','microbatch':index,'parameter_version':0})
        for (identity,x,target),a in zip(chunk,activations):
            pred=sum(w[d*h+h+j]*a[j] for j in range(h))+w[-1]
            dy=2*(pred-target)/n
            for j in range(h):
                dz=dy*w[d*h+h+j]*(1-a[j]*a[j]);grad[d*h+j]+=dz
                for k in range(d):grad[j*d+k]+=dz*x[k]
        events.append({'event':'B0','microbatch':index,'parameter_version':0})
    for index,chunk in enumerate(chunks):
        current=stage0_forward(chunk)
        events.append({'event':'F0','microbatch':index,'parameter_version':0})
        max_pending=max(max_pending,2 if pending is not None else 1)
        if pending is not None:
            prev_index,prev_chunk,prev_act=pending
            finish_stage1_and_backward(prev_index,prev_chunk,prev_act)
        pending=(index,chunk,current)
    if pending is not None:finish_stage1_and_backward(*pending)
    return {'loss':loss,'outputs':outputs,'gradients':grad,
            'parameters':[v-lr*g for v,g in zip(w,grad)],
            'events':events,'max_pending_activation_microbatches':max_pending,
            'sample_ids':[r[0] for r in data]}


def main():
    a=argparse.ArgumentParser();a.add_argument('--n',type=int,default=8);a.add_argument('--microbatch',type=int,default=4);a.add_argument('--repeat',type=int,default=5)
    args=a.parse_args();p=initialize();data=samples(args.n)
    ref=train_step(p,data,args.microbatch)
    result=interleaved(p,data,args.microbatch)
    def measure(fn):
        fn();times=[]
        for _ in range(args.repeat):
            start=time.perf_counter_ns();fn()
            times.append((time.perf_counter_ns()-start)/1e6)
        tracemalloc.start();fn();_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        return {'wall_ms':times,'median_wall_ms':statistics.median(times),'python_traced_peak_bytes':peak}
    baseline_measure=measure(lambda:train_step(p,data,args.microbatch))
    event_measure=measure(lambda:interleaved(p,data,args.microbatch))
    print(json.dumps({'workload':vars(args),'baseline_loss':ref['loss'],'loss_abs_error':abs(ref['loss']-result['loss']),
        'output_max_abs_error':max(abs(a-b) for a,b in zip(ref['outputs'],result['outputs'])),
        'gradient_max_abs_error':max(abs(a-b) for a,b in zip(ref['gradients'],result['gradients'])),
        'parameter_max_abs_error':max(abs(a-b) for a,b in zip(ref['parameters'],result['parameters'])),
        'sample_ids_equal':ref['sample_ids']==result['sample_ids'],
        'event_count':len(result['events']),'max_pending_activation_microbatches':result['max_pending_activation_microbatches'],
        'parameter_versions':sorted(set(e['parameter_version'] for e in result['events'])),
        'event_prefix':result['events'][:9],
        'baseline_measurement':baseline_measure,'event_measurement':event_measure},indent=2,allow_nan=False))


if __name__=='__main__':main()
