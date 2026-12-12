import json
import numpy as np
from particle import Engine, Finite, Gaussian, Nonlinear
from particle.genealogy import Genealogy
from particle.smoothing import Smoother
from particle.randomness import Randomness
from benchmarks.oracles import finite_paths
from benchmarks.full_path import summary as path_summary,once as path_once

seeds=[3,11,29,47,83,101,137,211]
report={}
p=[.4,.6];tr=[[1.,0.],[0.,1.]];em=[[.8,.2],[.1,.9]]
rows=[]
for seed in seeds:
    e=Engine(Finite(p,tr,em),n=2000,lag=8,seed=seed,threshold=0)
    e.step(0,0)
    prior=np.bincount(e.snapshot().states,minlength=2)/e.n
    for t,y in enumerate([1,1,0],1): current=e.step(t,y)
    ref=finite_paths(prior,tr,em,[0,1,1,0])
    errors=[]
    for lag in range(4):
        s=e.smoother.summary(lag)
        errors.extend([abs(s['mean']-ref['means'][3-lag]),abs(s['variance']+s['mean']**2-ref['second'][3-lag])])
    assert max(errors)<1e-10
    assert e.smoother.summary(0)=={k:current[k] for k in ('time','mean','variance','median')}
    rows.append([seed,max(errors)])
report['b_all_lags_mean_second_errors']=rows

# Independent explicit path replication, repeated parent instances; independently
# permute storage at each time and reindex edges, preserving instance graph.
rows=[]
for seed in seeds:
    rng=np.random.default_rng(seed);n=37;T=11
    xs=[];ws=[];ps=[];paths=None
    for t in range(T):
        x=rng.normal(size=n);w=rng.random(n);w/=w.sum()
        ids=np.arange(n) if t==0 else rng.integers(0,n,n)
        paths=x[:,None] if t==0 else np.column_stack([paths[ids],x])
        xs.append(x);ws.append(w);ps.append(ids)
    g=Genealogy(T-1)
    for t in range(T):g.append(t,xs[t],ws[t],ps[t])
    sm=Smoother(g,Randomness(seed));perms=[rng.permutation(n) for _ in range(T)]
    gp=Genealogy(T-1)
    for t in range(T):
        pi=perms[t]
        mapped=np.arange(n) if t==0 else np.argsort(perms[t-1])[ps[t][pi]]
        gp.append(t,xs[t][pi],ws[t][pi],mapped)
    sp=Smoother(gp,Randomness(seed))
    err=0.
    for lag in range(T):
        a=sm.summary(lag);b=sp.summary(lag);m,v,med=path_summary(paths[:,T-1-lag],ws[-1])
        for name,value in [('mean',m),('variance',v),('median',med)]:
            err=max(err,abs(a[name]-value),abs(b[name]-value))
    assert err<1e-10
    rows.append([seed,err])
report['independent_paths_multiplicity_and_permutations']=rows

# Explicit missing rows == gaps, even across repeated missing-only calls.
rows=[]
for seed in seeds:
    a,b=[Engine(Nonlinear(q=10,r=1),n=200,lag=8,seed=seed) for _ in range(2)]
    saved=None
    for t in range(40):
        value={0:0.,5:.4,19:1.,39:.2}.get(t)
        a.step(t,value)
        if t in (0,5,12,19,30,39):
            cur=b.step(t,value)
            np.testing.assert_array_equal(a.states,b.states)
            for lag in range(min(t,8)+1):
                assert a.smoother.summary(lag)==b.smoother.summary(lag)
            if saved is None:
                draw_a=a.smoother.sample(0,4)
                saved=(b.smoother.summary(0),b.smoother.sample(0,4),b.snapshot())
            else:
                assert saved[0]['time']==0
                assert saved[2].time==0
    assert b.history.bytes==9*200*24
    for lag in (9,40):
        try:b.smoother.summary(lag)
        except ValueError as exc:assert str(exc)=='history unavailable'
        else:raise AssertionError('unavailable silently substituted')
    # sample calls above perturb filter RNG in baseline. They are applied to
    # both twins at same boundary for same diagnostic sequence (see below).
    rows.append(seed)
report['missing_interleaved_pause_snapshot_seeds']=rows
print(json.dumps(report,indent=2))
