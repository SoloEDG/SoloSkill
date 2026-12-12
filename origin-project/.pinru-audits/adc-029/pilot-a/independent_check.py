import json, numpy as np
from particle import Engine, Finite, Gaussian, Nonlinear
from benchmarks.oracles import finite_paths
SEEDS=[3,11,29,47,83,101,137,211]
rows=[]
for seed in SEEDS:
    for transition in ([[1,0],[0,1]],[[0,1],[1,0]]):
        for obs in ([0,1,1,0],[None,1,None,0],[None,None,None,None]):
            e=Engine(Finite([.4,.6],transition,[[.8,.2],[.1,.9]]),n=100,threshold=0,seed=seed)
            first=e.step(0,obs[0]);prior=np.bincount(e.snapshot().states,minlength=2)/e.n
            for t in range(4):
                if t:r=e.step(t,obs[t])
                else:r=first
                ref=finite_paths(prior,transition,[[.8,.2],[.1,.9]],obs[:t+1])
                assert abs(r['log_evidence']-np.log(ref['evidence']))<1e-10
                for lag in range(t+1):
                    assert abs(e.smoother.summary(lag)['mean']-ref['means'][t-lag])<1e-10
    rows.append({'seed':seed,'independent_deterministic_finite_cases':6,'passed':True})

# Independent full path representation, same draws and model, verifies bootstrap
# weighted evidence and copied instances across each resampling threshold.
def reference(model,n,seed,threshold,observations):
    rng=np.random.default_rng(seed);w=np.full(n,1/n);z=0.
    outputs=[]
    for t,y in enumerate(observations):
        if t==0:path=model.initial(rng,n)[:,None]
        else:
            if 1/(w@w)<threshold*n:
                cdf=np.cumsum(w);cdf[-1]=1.
                ids=np.searchsorted(cdf,(rng.random()+np.arange(n))/n,side='right')
                path=path[ids].copy();w=np.full(n,1/n)
            x=model.transition(rng,path[:,-1],t)
            path=np.column_stack((path,x))
        ll=np.zeros(n) if y is None else model.loglik(path[:,-1],y)
        raw=np.log(w)+ll;m=raw.max();inc=m+np.log(np.exp(raw-m).sum())
        w=np.exp(raw-inc);z+=inc
        outputs.append((path.copy(),w.copy(),z))
    return outputs

resampling=[]
for seed in SEEDS:
    for threshold in (0,.5,1):
        for model in (Finite([.4,.6],[[0,1],[1,0]],[[.8,.2],[.1,.9]]),Nonlinear()):
            obs=[0,1,None,0,1,1,None,0]
            ref=reference(model,100,seed,threshold,obs)
            e=Engine(model,n=100,lag=8,seed=seed,threshold=threshold)
            maxerr=0.
            for t,y in enumerate(obs):
                r=e.step(t,y);path,w,z=ref[t]
                assert np.array_equal(e.states,path[:,-1])
                assert abs(r['log_evidence']-z)<1e-10
                for lag in range(t+1):
                    s=e.smoother.summary(lag);x=path[:,t-lag];mu=w@x
                    err=max(abs(s['mean']-mu),abs(s['variance']-w@((x-mu)**2)))
                    maxerr=max(maxerr,err);assert err<1e-10
                    order=np.argsort(x,kind='stable');median=x[order[min(np.searchsorted(np.cumsum(w[order]),.5),99)]]
                    assert s['median']==median
            resampling.append([seed,threshold,type(model).__name__,maxerr])

retry=[]
for seed in SEEDS:
    for bad in (float('nan'),float('inf'),9):
        a,b=[Engine(Finite([.4,.6],[[.7,.3],[.2,.8]],[[.8,.2],[.1,.9]]),n=100,seed=seed) for _ in range(2)]
        a.step(0,0);b.step(0,0);before=a.weights.log_evidence
        try:a.step(3,bad)
        except ValueError:pass
        else:raise AssertionError('accepted bad input')
        assert a.clock.last==0 and a.weights.log_evidence==before
        assert a.step(3,1)==b.step(3,1)
        assert np.array_equal(a.states,b.states)
    a,b=[Engine(Gaussian(),n=100,seed=seed,lag=6) for _ in range(2)]
    a.step(0,.2);b.step(0,.2)
    a.step(4,.7)
    for t in (1,2,3):b.step(t,None)
    assert a.step(5,None)==(b.step(4,.7) and b.step(5,None))
    for lag in range(6):assert a.smoother.summary(lag)==b.smoother.summary(lag)
    retry.append([seed,True])

# Deterministic particle collapse with nonzero model support is not model zero.
m=Finite([1-1e-12,1e-12],[[1,0],[0,1]],[[1,0],[0,1]])
e=Engine(m,n=2)
try:e.step(0,1)
except ValueError as err:
    assert str(err)=='particle support exhausted' and e.clock.last is None
else:raise AssertionError('particle collapse accepted')
print(json.dumps({'finite':rows,'resampling_reference':resampling,'retry_and_gap':retry,'particle_collapse':'distinguished and rolled back'},indent=2))
