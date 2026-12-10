"""External independent path references for segmented CTC research."""
import json
import math
import os
from pathlib import Path
import resource
import statistics
import sys
import time

import numpy as np

ROOT=Path("/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-017")
sys.path.insert(0,str(ROOT))
from alignlab.kernel import align
from alignlab.fixtures import demo
from alignlab.train import Model,align_sample,step


def fixture(t,u,v):
    rng=np.random.default_rng(17)
    x=rng.integers(-16,17,(t,v)).astype("float64")/8
    ys=tuple(int(y) for y in rng.integers(1,v,u))
    return x,ys


def measure(fn,repeats=5):
    fn()
    out=[]
    for _ in range(repeats):
        start=time.perf_counter_ns()
        value=fn()
        out.append(time.perf_counter_ns()-start)
    return value,{"median_ns":statistics.median(out),"samples_ns":out}


def lognormal(x):
    centered=x-np.max(x,axis=1,keepdims=True)
    return centered-np.logaddexp.reduce(centered,axis=1,keepdims=True)


class Chain:
    def __init__(self, labels, vocab):
        self.symbol=np.array([0]+[v for label in labels for v in (label,0)],dtype=int)
        self.size=len(self.symbol)
        self.vocab=vocab
        self.skip=np.zeros(self.size,bool)
        self.skip[2:]=(self.symbol[2:]!=0)&(self.symbol[2:]!=self.symbol[:-2])
        self.first=np.full(self.size,-np.inf)
        self.first[0]=0
        self.last=np.full(self.size,-np.inf)
        self.last[-min(self.size,2):]=0

    def forward(self,past,emission):
        one=np.r_[-np.inf,past[:-1]]
        two=np.full(self.size,-np.inf)
        two[2:]=np.where(self.skip[2:],past[:-2],-np.inf)
        return emission[self.symbol]+np.logaddexp(np.logaddexp(past,one),two)

    def previous(self,following,emission):
        here=following+emission[self.symbol]
        one=np.r_[here[1:],-np.inf]
        two=np.full(self.size,-np.inf)
        two[:-2]=np.where(self.skip[2:],here[2:],-np.inf)
        return np.logaddexp(np.logaddexp(here,one),two)

    def transfer(self,rows):
        """Independent fragment transfer for all feasible entry states."""
        transfer=np.full((self.size,self.size),-np.inf)
        transfer[np.diag_indices(self.size)]=0
        for row in rows:
            one=np.full_like(transfer,-np.inf)
            two=np.full_like(transfer,-np.inf)
            one[1:]=transfer[:-1]
            two[2:]=np.where(self.skip[2:,None],transfer[:-2],-np.inf)
            transfer=row[self.symbol,None]+np.logaddexp(np.logaddexp(transfer,one),two)
        return transfer

    def checkpoint(self,x,chunk,transfer=False,start_at=0,snapshot=None):
        logs=lognormal(x)
        saved=[]
        state=self.first if snapshot is None else snapshot
        for j in range(start_at,len(logs),chunk):
            stop=min(j+chunk,len(logs))
            saved.append((j,stop,state))
            if transfer:
                state=np.logaddexp.reduce(self.transfer(logs[j:stop])+state[None,:],axis=1)
            else:
                for row in logs[j:stop]:
                    state=self.forward(state,row)
        return saved,state

    def posterior(self,x,saved,end,stop=0,alpha_dtype="float64",emit=True,right=None):
        logs=lognormal(x)
        z=np.logaddexp.reduce(end+self.last)
        after=self.last if right is None else right
        result=np.zeros_like(x) if emit else None
        blank=0.0
        for start,last,previous in reversed(saved):
            if last<=stop:
                break
            fragment=np.zeros((last-start,self.size),dtype=alpha_dtype)
            for local,t in enumerate(range(start,last)):
                previous=self.forward(previous,logs[t])
                fragment[local]=previous
            for t in range(last-1,max(start,stop)-1,-1):
                weights=np.exp(fragment[t-start].astype("float64")+after-z)
                if emit:
                    result[t]=np.bincount(self.symbol,weights,minlength=self.vocab)
                else:
                    blank+=float(weights[self.symbol==0].sum())
                after=self.previous(after,logs[t])
        return float(-z),result,after,blank


def g1():
    toy=np.array([[0.,3.,0.],[2.,1.,0.],[3.,0.,0.],[0.,3.,0.]])
    full=align(toy.tolist(),[1,1])
    naive=[align(q.tolist(),[1,1]).feasible for q in (toy[:2],toy[2:])]
    assert full.feasible and naive==[False,False]
    x,labels=fixture(192,12,8)
    ref=align(x.tolist(),labels)
    chain=Chain(labels,8)
    def run(transfer):
        saved,end=chain.checkpoint(x,37,transfer)
        return chain.posterior(x,saved,end)[:2]
    ordinary,a=measure(lambda:run(False))
    alternate,b=measure(lambda:run(True))
    def error(res):
        return max(abs(res[0]-ref.loss),float(np.max(np.abs(res[1]-np.array(ref.posterior)))))
    assert error(ordinary)<1e-9 and error(alternate)<1e-9
    return {"whole_feasible":full.feasible,"independent_windows_feasible":naive,
            "boundary_ms":a,"transfer_ms":b,"reference_errors":[error(ordinary),error(alternate)],
            "shape":[192,12,8],"time_shard":37}


def f1():
    x,labels=fixture(384,24,48)
    chunks=(slice(0,3),slice(3,8),slice(8,48))
    def combined(x):
        peaks=np.maximum.reduce([np.max(x[:,s],axis=1) for s in chunks])
        parts=[np.exp(x[:,s]-peaks[:,None]).sum(axis=1) for s in chunks]
        return peaks+np.log(np.add.reduce(parts))
    def global_reference(x):
        return np.logaddexp.reduce(x,axis=1)
    temp=np.array([[0.0,0.0,10.0,11.0],[4.0,2.0,0.0,1.0]])
    ref=align(temp.tolist(),[1])
    partial=np.concatenate([lognormal(temp[:,:2]),lognormal(temp[:,2:])],axis=1)
    wrong=align(partial.tolist(),[1])
    assert abs(ref.loss-wrong.loss)>3
    a,clock1=measure(lambda:combined(x))
    b,clock2=measure(lambda:global_reference(x))
    assert np.max(np.abs(a-b))<1e-12
    normalized=x-a[:,None]
    same=align(normalized.tolist(),labels)
    direct=align(x.tolist(),labels)
    assert np.max(np.abs(np.array(same.gradient)-direct.gradient))<1e-10
    shifted=x.copy()
    shifted[:,8:]+=40
    wrong_version=align(shifted.tolist(),labels)
    assert abs(wrong_version.loss-direct.loss)>100
    return {"layout":[384,24,48],"split_widths":[3,5,40],"part_local_loss":wrong.loss,"whole_loss":ref.loss,
            "one_generation_late_loss":wrong_version.loss,"correct_loss":direct.loss,
            "distributed_normalizer":clock1,"flat_normalizer":clock2}


def f2():
    x,labels=fixture(180,29,8)
    chain=Chain(labels,8)
    saved,last=chain.checkpoint(x,20)
    _,reference,_,_=chain.posterior(x,saved,last)
    cut=73
    # Preserve the exact left frontier from the old forward pass.
    history,frontier=chain.checkpoint(x[:cut],21)
    left_copy=frontier.copy()
    # Deliberately choose a different partition after interruption.
    tail,last2=chain.checkpoint(x,13,start_at=cut,snapshot=left_copy)
    _,tail_only,_,_=chain.posterior(x,tail,last2,stop=cut)
    assert np.max(np.abs(tail_only[cut:]-reference[cut:]))<1e-10
    false_tail,last3=chain.checkpoint(x,13,start_at=cut,snapshot=chain.first)
    _,lost,_,_=chain.posterior(x,false_tail,last3,stop=cut)
    assert np.max(np.abs(lost[cut:]-reference[cut:]))>0.1
    # A backward checkpoint at a reverse-band boundary reconstructs the
    # continuation from the right, not just the previous alpha.
    _,_,suffix_at_cut,_=chain.posterior(x,tail,last2,stop=cut)
    prefix_post=chain.posterior(x[:cut],history,last2,right=suffix_at_cut)[1]
    resumed_error=float(np.max(np.abs(np.r_[prefix_post,tail_only[cut:]]-reference)))
    assert resumed_error<1e-10
    time_1,a=measure(lambda:chain.posterior(x,saved,last))
    time_2,b=measure(lambda:chain.posterior(x[:cut],history,last2,right=suffix_at_cut))
    return {"layout":[180,29,8],"boundary":cut,"left_shape":len(left_copy),"right_shape":len(suffix_at_cut),
            "lost_state_error":float(np.max(np.abs(lost[cut:]-reference[cut:]))),
            "full_backward":a,"remaining_prefix_backward":b,"resumed_error":resumed_error,"author_scope":"local numeric reference, no crash or cross-process checkpoint transfer exercised"}


def f4(kind):
    x,labels=fixture(3840,401,8)
    chain=Chain(labels,8)
    if kind=="sample-only":
        return {"rss":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    # The control constructs the complete native posterior and gradient.
    if kind=="native":
        times=[]
        for _ in range(3):
            start=time.perf_counter_ns()
            result=align(x.tolist(),labels)
            times.append(time.perf_counter_ns()-start)
        blank=math.fsum(row[0] for row in result.posterior)
        loss=result.loss
        posterior=np.array(result.posterior); gradient=np.array(result.gradient)
    else:
        times=[]
        for _ in range(3):
            start=time.perf_counter_ns()
            saved,end=chain.checkpoint(x,64)
            loss,posterior,_,_=chain.posterior(x,saved,end)
            gradient=np.exp(lognormal(x))-posterior
            times.append(time.perf_counter_ns()-start)
        blank=float(posterior[:,0].sum())
    np.savez_compressed(Path(__file__).parent/f"numeric-f4-{kind}.npz",posterior=posterior,gradient=gradient)
    return {"layout":[len(x),len(labels),x.shape[1]],"method":kind,"rss":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "blank":blank,"loss":loss,"median_ns":statistics.median(times),"ns":times}


def lang_exact(x,patterns,windows=None):
    """Forward/backward on unique observed-prefix states; no path is counted twice."""
    logs=lognormal(x)
    initial=(tuple(range(len(patterns))),0,0)
    emissions=[]
    layers=[{initial:0.0}]
    windows=windows or tuple(tuple((0,len(x)) for _ in rule) for rule in patterns)
    for t,row in enumerate(logs):
        after={}
        arcs=[]
        for before,prefix_mass in layers[-1].items():
            known,pos,prev=before
            for code,emission in enumerate(row):
                if not code:
                    new=(known,pos,code)
                else:
                    repeated=code==prev
                    at=pos-1 if repeated else pos
                    matching=tuple(rule for rule in known if at<len(patterns[rule])
                                   and code in patterns[rule][at]
                                   and windows[rule][at][0]<=t<windows[rule][at][1])
                    if not matching:
                        continue
                    new=(matching,pos if repeated else pos+1,code)
                arcs.append((before,new,code,emission))
                after[new]=np.logaddexp(after.get(new,-np.inf),prefix_mass+emission)
        layers.append(after)
        emissions.append(arcs)
    live={state:0.0 for state in layers[-1] if any(len(patterns[r])==state[1] for r in state[0])}
    z=float(np.logaddexp.reduce([layers[-1][state] for state in live]))
    posterior=np.zeros_like(x)
    for t in range(len(x)-1,-1,-1):
        prior={}
        for before,new,code,weight in emissions[t]:
            if new not in live:
                continue
            suffix=weight+live[new]
            posterior[t,code]+=math.exp(layers[t][before]+suffix-z)
            prior[before]=np.logaddexp(prior.get(before,-np.inf),suffix)
        live=prior
    return -z,posterior


def g3():
    x=np.array([[0.,3.,2.],[2.,3.,2.],[2.,1.,3.],[1.,2.,1.]])
    patterns=(((1,2),(1,)),((2,),(1,2)))
    import itertools
    sequences=[tuple(rule) for template in patterns for rule in itertools.product(*template)]
    comp=lambda seqs: -math.log(math.fsum(math.exp(-align(x.tolist(),target).loss) for target in seqs))
    duplicate=comp(sequences); unique=comp(set(sequences))
    assert duplicate<unique
    got,post=lang_exact(x,patterns)
    assert abs(got-unique)<1e-12 and np.max(np.abs(post.sum(axis=1)-1))<1e-12
    y=np.random.default_rng(17).integers(-8,9,(96,4)).astype("float64")/8
    long_patterns=tuple(tuple((1+((i+j)%3),1+((i+j+1)%3)) for i in range(12)) for j in range(3))
    def signed_union(x,patterns,windows=None):
        windows=windows or tuple(tuple((0,len(x)) for _ in rule) for rule in patterns)
        terms=[]
        for count in range(1,len(patterns)+1):
            for selection in itertools.combinations(range(len(patterns)),count):
                intersection=tuple(tuple(sorted(set.intersection(*(set(m) for m in step))))
                                   for step in zip(*(patterns[k] for k in selection)))
                ranges=tuple((max(pair[0] for pair in group),min(pair[1] for pair in group))
                             for group in zip(*(windows[k] for k in selection)))
                if all(intersection) and all(left<right for left,right in ranges):
                    loss,posterior=lang_exact(x,(intersection,),(ranges,))
                    terms.append((loss,(-1)**(count+1),posterior))
        base=min(term[0] for term in terms)
        weights=[sign*math.exp(base-loss) for loss,sign,_ in terms]
        total=math.fsum(weights)
        return base-math.log(total),sum((w*term[-1] for term,w in zip(terms,weights)),np.zeros_like(x))/total
    narrow=(((0,1),),)
    no_dwell=lang_exact(np.ones((2,2)),(((1,),),),narrow)
    assert abs(no_dwell[0]-math.log(4))<1e-12
    spans=tuple(tuple((max(0,4*j-k),min(96,14+8*j)) for j in range(12)) for k in range(3))
    result,clock=measure(lambda:lang_exact(y,long_patterns,spans))
    union,b=measure(lambda:signed_union(y,long_patterns,spans))
    assert abs(union[0]-result[0])<1e-9 and np.max(np.abs(union[1]-result[1]))<1e-9
    return {"duplicate_loss":duplicate,"unique_loss":unique,"independent_exact_loss":got,
            "shape":[96,4,3,12],"large_loss":result[0],"prototype":clock,"signed_intersections":b,"strict_window_no_dwell_loss":no_dwell[0]}


if __name__=="__main__":
    target=sys.argv[1]
    results={"g1":g1,"f1":f1,"f2":f2,"f4":lambda:f4(sys.argv[2]),"g3":g3}[target]()
    print(json.dumps(results,indent=2))
