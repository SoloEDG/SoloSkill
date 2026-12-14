"""Independent cycle enumerator and same-scope covariance-table benchmark."""
from pathlib import Path
import sys,itertools,math,time,statistics,tracemalloc,json,platform
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from pt import Sampler,Proposal
from pt.frequency import cycle_kernel,moments

def independent_cycle(model,betas,proposal,mixtures):
    n=len(model.base);states=tuple(itertools.product(range(n),repeat=len(betas)))
    marginals=[];locals_=[]
    for beta,mix in zip(betas,mixtures):
        mass=np.asarray([p*(1 if beta==0 else b**(4*beta)) for p,b in zip(model.prior,model.base)])
        marginals.append(mass/sum(mass));q=np.zeros((n,n))
        for x in range(n):
            q[x,x]+=proposal.hold;q[x,:]+=(1-proposal.hold)*mix/n
            q[x,(x+1)%n]+=(1-proposal.hold)*(1-mix)*proposal.clockwise
            q[x,(x-1)%n]+=(1-proposal.hold)*(1-mix)*(1-proposal.clockwise)
        local=np.zeros((n,n))
        for x in range(n):
            for y in range(n):
                a=0 if not mass[y] else (1 if not mass[x] else min(1,mass[y]*q[y,x]/(mass[x]*q[x,y])))
                local[x,y]+=q[x,y]*a;local[x,x]+=q[x,y]*(1-a)
        locals_.append(local)
    target=np.asarray([math.prod(marginals[k][x] for k,x in enumerate(s)) for s in states])
    local=locals_[0]
    for mat in locals_[1:]:local=np.kron(local,mat)
    index={s:i for i,s in enumerate(states)};phases=[]
    for phase in (0,1):
        sweep=np.eye(len(states))
        for a in range(phase,len(betas)-1,2):
            swap=np.zeros_like(sweep)
            for i,s in enumerate(states):
                t=list(s);t[a],t[a+1]=t[a+1],t[a];t=tuple(t)
                acceptance=0 if not target[index[t]] else (1 if not target[i] else min(1,target[index[t]]/target[i]))
                swap[i,i]+=1-acceptance;swap[i,index[t]]+=acceptance
            sweep=sweep@swap
        phases.append(local@sweep)
    return states,target,phases[0]@phases[1]

def direct_moments(target,kernel,indicator,count):
    center=float(target@indicator);propagated=indicator.copy();cov=[]
    for lag in range(count):
        cov.append(float((target*indicator)@propagated)-center**2)
        propagated=kernel@propagated
    table=[[cov[abs(i-j)] for j in range(count)] for i in range(count)]
    return center,math.fsum(math.fsum(row) for row in table)/count**2,table

def complete(reference=False,seed=30):
    sampler=Sampler(seed=seed,warmup=0,proposal=Proposal(hold=.9));sampler.run(1024)
    from pt.frequency import _diagnose
    def pair_table_moments(pi,k,g,n):
        center,variance,table=direct_moments(pi,k,g,n)
        return center,variance
    states,target,kernel,result=_diagnose(sampler.collector.samples,sampler.model,
        sampler.betas,sampler.proposal,sampler.warmup.current(),
        moment_function=pair_table_moments if reference else moments)
    return sampler,states,target,kernel,result

def main():
    actual=complete();reference=complete(True)
    other=independent_cycle(actual[0].model,actual[0].betas,actual[0].proposal,actual[0].warmup.current())
    _,independent_variance,_=direct_moments(other[1],other[2],np.asarray([float(s[0]==0) for s in other[0]]),512)
    error=abs(actual[-1]['variance']-independent_variance)
    assert error<1e-12
    assert np.max(np.abs(actual[3]-other[2]))<1e-12
    assert actual[-1]==actual[0].cycle_frequency()
    records=[];Path('/work/samples').mkdir(exist_ok=True)
    for seed in range(30,46):
        s,_,_,_,result=complete(seed=seed);records.append(dict(seed=seed,**result))
        Path(f'/work/samples/seed-{seed}.json').write_text(json.dumps([r.__dict__ for r in s.collector.samples]))
    timings={}
    for name,fn in [('optimized',lambda:complete()),('pair_table_reference',lambda:complete(True))]:
        fn();raw=[]
        for _ in range(5):
            start=time.perf_counter();out=fn();raw.append(time.perf_counter()-start)
        del out
        tracemalloc.start();out=fn();current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        timings[name]=dict(seconds=raw,median_seconds=statistics.median(raw),python_peak_bytes=peak,current_with_output_bytes=current)
    evidence=dict(python=platform.python_version(),numpy=np.__version__,variance_error=error,pair_table_variance=reference[-1]['variance'],independent_variance=independent_variance,kernel_max_error=float(np.max(np.abs(actual[3]-other[2]))),seed_results=records,performance=timings,scope='Full sampler initialization, 1024 steps and all raw samples, identical sample validation, two-phase matrix preparation and canonical 512-point diagnostic output. Returned sampler/states/target/kernel/result alive. Direct pair table temporary; included in peak. One warmup, five raw timings, independent tracemalloc run, no interpreter baseline or JSON serialization.')
    Path('/work/evidence.json').write_text(json.dumps(evidence,indent=2))
    print(json.dumps({k:v for k,v in evidence.items() if k!='seed_results'},indent=2))
    for r in records:print(r['seed'],r['frequency'],r['deviation'],r['z'])
if __name__=='__main__':main()
