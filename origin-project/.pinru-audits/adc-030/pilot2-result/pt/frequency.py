"""Exact stationary finite-length uncertainty at two-step cycle endpoints."""
import math
import numpy as np
from .exact import joint

def cycle_kernel(model, betas, proposal, mixtures):
    states, target, even = joint(model, betas, proposal, mixtures, phase=0)
    _, _, odd = joint(model, betas, proposal, mixtures, phase=1)
    return states, np.asarray(target), np.asarray(even) @ np.asarray(odd)

def moments(target, kernel, indicator, count):
    if count <= 0:return None, None
    center=float(target @ indicator);centered=indicator-center
    weighted=target*centered;propagated=centered.copy()
    terms=[count*float(weighted @ propagated)]
    for lag in range(1,count):
        propagated=kernel @ propagated
        terms.append(2*(count-lag)*float(weighted @ propagated))
    variance=math.fsum(terms)/count**2
    if variance < -1e-14:raise ArithmeticError('negative variance')
    return center,max(0.0,variance)

def _diagnose(samples,model,betas,proposal,mixtures,state=0,moment_function=moments):
    """Caller guarantees stationary initialization and fixed kernel.
    Sampler.cycle_frequency checks these conditions for its own records.
    """
    if not 0<=state<len(model.base):raise ValueError('indicator state')
    rows=tuple(samples)
    for i,row in enumerate(rows):
        if row.beta!=1 or row.slot!=0 or row.model_id!=model.identity:
            raise ValueError('requires post-exchange cold-slot records')
        if i and row.step!=rows[i-1].step+1:raise ValueError('requires contiguous records')
    steps={row.step for row in rows}
    endpoints=tuple(row for row in rows if row.step%2==1 and row.step-1 in steps)
    count=len(endpoints)
    if not count:return (),None,None,dict(available=False,count=0,frequency=None,center=None,variance=None,stderr=None,deviation=None,z=None,endpoint_steps=())
    states,target,kernel=cycle_kernel(model,betas,proposal,mixtures)
    indicator=np.asarray([float(x[0]==state) for x in states])
    center,variance=moment_function(target,kernel,indicator,count)
    observed=sum(row.state==state for row in endpoints)/count;stderr=math.sqrt(variance)
    return states,target,kernel,dict(available=True,count=count,frequency=observed,center=center,variance=variance,stderr=stderr,deviation=observed-center,z=(observed-center)/stderr if stderr else None,endpoint_steps=tuple(row.step for row in endpoints))


def cycle_frequency(samples,model,betas,proposal,mixtures,state=0):
    """Stationary complete-cycle frequency; caller guarantees fixed kernel."""
    return _diagnose(samples,model,betas,proposal,mixtures,state)[-1]
