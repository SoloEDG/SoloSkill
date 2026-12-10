"""Real row-owned, preloaded IPC reference for the G4 budget."""
import math
import multiprocessing as mp
from pathlib import Path
import statistics
import time
import json
from reference import fixture,lse
from masslab import evaluate

def owner(pipe,x,a,y,eps):
    c=[[math.fsum((v-w)**2 for v,w in zip(point,target)) for target in y] for point in x]
    while True:
        message=pipe.recv()
        if message is None:break
        g,finish=message
        f=[eps*(math.log(a[i])-lse([(g[j]-c[i][j])/eps for j in range(len(y))])) for i in range(len(x))]
        if not finish:
            pipe.send([lse([(f[i]-c[i][j])/eps for i in range(len(x))]) for j in range(len(y))])
        else:
            p=[[math.exp((f[i]+g[j]-c[i][j])/eps) for j in range(len(y))] for i in range(len(x))]
            obj=math.fsum(v*c[i][j]+eps*v*(math.log(v)-1) for i,row in enumerate(p) for j,v in enumerate(row) if v)
            grad=math.fsum(v*c[i][j] for i,row in enumerate(p) for j,v in enumerate(row))
            pipe.send((obj,grad))
    pipe.close()

def run(pipes,b,eps):
    g=[0.]*len(b)
    for iteration in range(2000):
        for pipe in pipes:pipe.send((g,False))
        partials=[pipe.recv() for pipe in pipes]
        new=[eps*(math.log(b[j])-lse([r[j] for r in partials])) for j in range(len(b))]
        delta=max(abs(v-w) for v,w in zip(new,g))
        g=new
        if delta<1e-12:break
    for pipe in pipes:pipe.send((g,True))
    results=[pipe.recv() for pipe in pipes]
    return {'value':math.fsum(r[0] for r in results),'gradient':math.fsum(r[1] for r in results),'iterations':iteration+1}

def main():
    r=fixture(32,24)
    ctx=mp.get_context('spawn')
    children=[];pipes=[]
    start=0
    for count in (3,7,22):
        parent,child=ctx.Pipe()
        p=ctx.Process(target=owner,args=(child,r['x'][start:start+count],r['a'][start:start+count],r['y'],r['epsilon']))
        p.start();child.close()
        children.append(p);pipes.append(parent)
        start+=count
    # Exclude startup with one complete warmup.
    run(pipes,r['b'],r['epsilon'])
    clocks=[]
    for _ in range(3):
        before=time.perf_counter_ns()
        output=run(pipes,r['b'],r['epsilon'])
        clocks.append(time.perf_counter_ns()-before)
    expected=evaluate(r)
    output.update(times_ns=clocks,median_ns=statistics.median(clocks),budget_ns=math.ceil(statistics.median(clocks)*2),
                  value_error=abs(output['value']-expected['value']),gradient_error=abs(output['gradient']-expected['gradient']))
    for pipe in pipes:pipe.send(None)
    for p in children:p.join();assert p.exitcode==0
    Path(__file__).with_name('distributed-reference.json').write_text(json.dumps(output,indent=2))
    print(json.dumps(output,indent=2))
if __name__=='__main__':main()
