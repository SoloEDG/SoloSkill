import json
import numpy as np
from particle import Engine,Finite,Gaussian
from .oracles import finite_paths,kalman

PRIOR=[.4,.6];TRANSITION=[[1.,0.],[0.,1.]];EMISSION=[[.8,.2],[.1,.9]]
SEEDS=[3,11,29,47,83,101,137,211]

def run():
    evidence=[]; smooth=[]
    for seed in SEEDS:
        e=Engine(Finite(PRIOR,TRANSITION,EMISSION),n=2000,lag=8,seed=seed,threshold=0)
        e.step(0,0)
        prior=np.bincount(e.snapshot().states,minlength=2)/e.n
        for t,y in enumerate([1,1,0],1):e.step(t,y)
        ref=finite_paths(prior,TRANSITION,EMISSION,[0,1,1,0])
        evidence.append([seed,e.weights.log_evidence,float(np.log(ref['evidence']))])
        smooth.append([seed,e.smoother.summary(3)['mean'],float(ref['means'][0])])
    rows={'a':{'columns':['seed','reported_log_evidence','independent_empirical_log_evidence'],'runs':evidence},'b':{'columns':['seed','reported_historical_mean','independent_empirical_mean'],'runs':smooth}}
    missing=[]
    for seed in SEEDS:
        e=Engine(Gaussian(a=1,q=1,r=1,variance=0),n=4000,seed=seed)
        e.step(0,None);r=e.step(1,None);missing.append([seed,r['variance'],1.])
    rows['c']={'columns':['seed','variance','analytic_variance'],'runs':missing}
    e=Engine(Finite([1.,0.],TRANSITION,[[1.,0.],[1.,0.]]),n=100)
    rows['d']={'reported':e.step(0,1),'expected_valid':False}
    e=Engine(Gaussian(),lag=2,n=50)
    for t in range(5):e.step(t,.2)
    try:rows['e']={'requested_lag':4,'reported':e.smoother.summary(4),'expected':'history unavailable'}
    except ValueError:rows['e']={'status':'unavailable'}
    e=Engine(Gaussian(),n=50);e.step(0,0.)
    try:e.step(1,float('nan'))
    except ValueError:pass
    try:rows['f']={'retry':e.step(1,0.),'expected':'accepted'}
    except ValueError as err:rows['f']={'retry_error':str(err),'expected':'accepted'}
    random=[]
    for seed in SEEDS:
        left,right=[Engine(Gaussian(),n=1000,seed=seed) for _ in range(2)]
        for t,y in enumerate([0.,.5,-.3,1.]):
            left.step(t,y);right.step(t,y)
            if t<3:right.smoother.sample(0,5)
        random.append([seed,float(np.max(abs(left.states-right.states)))])
    rows['g']={'columns':['seed','state_difference_after_read_only_diagnostics'],'runs':random,'expected':0.}
    large=[]
    for seed in SEEDS:
        e=Engine(Gaussian(mean=1e12,variance=1,q=0),n=4000,seed=seed)
        r=e.step(0,None);x=e.snapshot().states;w=e.snapshot().weights
        center=float(x[0]);m=float(np.dot(w,x-center));ref=float(np.dot(w,(x-center-m)**2))
        large.append([seed,r['variance'],ref])
    rows['h']={'columns':['seed','reported_variance','independent_centered_variance'],'runs':large}
    e=Engine(Gaussian(),n=200,seed=29);r=e.step(0,2.)
    f=e.snapshot();order=np.argsort(f.states);i=min(np.searchsorted(np.cumsum(f.weights[order]),.5),e.n-1)
    rows['i']={'reported_median':r['median'],'empirical_weighted_median':float(f.states[order[i]])}
    e=Engine(Gaussian(),n=200,seed=29);e.step(0,0.);before=e.smoother.summary(0);e.snapshot().states[:]=100.
    rows['j']={'before':before,'after_external_snapshot_edit':e.smoother.summary(0),'expected':'unchanged'}
    e=Engine(Gaussian(),n=200,lag=5);e.step(0,0.);e.step(2,.1);e.step(5,.2)
    rows['k']={'current_time':5,'requested_elapsed_lag':2,'reported':e.smoother.summary(2),'expected_time':3}
    try:
        e=Engine(Gaussian(q=float('nan')),n=100);rows['l']={'reported':e.step(0,0.),'expected':'configuration rejected'}
    except ValueError as err:rows['l']={'rejected':str(err)}
    return rows

if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=True))
