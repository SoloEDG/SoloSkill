"""Owners retain scores and gradients; coordinator receives probability and state summaries."""
import importlib.util
import json
import math
from pathlib import Path
import numpy as np

spec=importlib.util.spec_from_file_location("numeric",Path(__file__).with_name("numeric-probes.py"))
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)


class Owner:
    def __init__(self, symbols, logits, generation=0):
        self.symbols=symbols
        self.logits=logits
        self.generation=generation
        self.assigned={int(k):j for j,k in enumerate(symbols)}
        self.relative=None

    def max_rows(self):
        return self.logits.max(axis=1)

    def mass(self, centers):
        self.relative=self.logits-centers[:,None]
        return np.exp(self.relative).sum(axis=1)

    def contributions(self,states,at,pre,relative_mass,reverse):
        ids=[i for i,s in enumerate(states) if s in self.assigned]
        ix=[self.assigned[int(states[i])] for i in ids]
        mass=self.relative[at,ix]
        if relative_mass is not None:
            mass=mass-relative_mass[at]
        return ids,pre[ids]+mass

    def local_gradient(self,conditional,state_labels,normalizer):
        index=np.zeros_like(self.logits)
        for j,key in enumerate(self.symbols):
            index[:,j]=conditional[:,state_labels==key].sum(axis=1)
        return np.exp(self.relative-normalizer[:,None])-index


def coordinator(owners,labels,generation,normalize_path):
    vocab=sum(len(owner.symbols) for owner in owners)
    if sorted(key for o in owners for key in o.symbols)!=list(range(vocab)):
        raise ValueError("duplicate or missing vocabulary")
    if any(o.generation!=generation for o in owners):
        raise ValueError("score batch includes older generation")
    peak=np.maximum.reduce([o.max_rows() for o in owners])
    normalizer=np.log(np.add.reduce([o.mass(peak) for o in owners]))
    chain=base.Chain(labels,vocab)
    symbol=chain.symbol
    traces=[]
    path_normalizer=normalizer if normalize_path else None
    head=chain.first
    for t in range(len(peak)):
        one=np.r_[-np.inf,head[:-1]]
        two=np.full(chain.size,-np.inf)
        two[2:]=np.where(chain.skip[2:],head[:-2],-np.inf)
        pre=np.logaddexp(np.logaddexp(head,one),two)
        head=np.empty(chain.size)
        for owner in owners:
            ids,data=owner.contributions(symbol,t,pre,path_normalizer,False)
            head[ids]=data
        traces.append(head)
    log_mass=float(np.logaddexp.reduce(head+chain.last))
    loss=-log_mass + (0 if normalize_path else math.fsum(normalizer))
    conditional=np.zeros((len(peak),chain.size))
    back=chain.last
    for t in reversed(range(len(peak))):
        conditional[t]=np.exp(traces[t]+back-log_mass)
        emit=np.empty(chain.size)
        for owner in owners:
            ids,partial=owner.contributions(symbol,t,back,path_normalizer,True)
            emit[ids]=partial
        two=np.full(chain.size,-np.inf)
        two[:-2]=np.where(chain.skip[2:],emit[2:],-np.inf)
        back=np.logaddexp(np.logaddexp(emit,np.r_[emit[1:],-np.inf]),two)
    # The harness requests owners' local gradients only for independent comparison.
    return loss,[o.local_gradient(conditional,symbol,normalizer) for o in owners]


def check(x,labels):
    vocab=x.shape[1]
    edges=[0,3,8,vocab] if vocab>8 else [0,1,vocab]
    owners=[Owner(list(range(a,b)),x[:,a:b]) for a,b in zip(edges,edges[1:])]
    expected=base.align(x.tolist(),labels)
    outputs=[]
    for normalized in (True,False):
        result,logs=base.measure(lambda:coordinator(owners,labels,0,normalized),3)
        error=max(abs(result[0]-expected.loss),
                  float(np.max(np.abs(np.concatenate(result[1],axis=1)-np.array(expected.gradient)))))
        assert error < 1e-8
        outputs.append({"path_normalized":normalized,"max_error":error,"clock":logs})
    owners[1].generation=-1
    try:
        coordinator(owners,labels,0,True)
    except ValueError as e:
        return outputs,str(e)
    raise AssertionError("accepted stale generation")


def main():
    x,labels=base.fixture(384,24,48)
    ordinary,stale=check(x,labels)
    extreme=np.full((7,3),1e308)
    very_large,_=check(extreme,(1,1))
    print(json.dumps({"ordinary":ordinary,"equal_1e308":very_large,"stale":stale,
                      "scope":"complete local simulation of owner arithmetic and path updates; no IPC protocol or optimizer replay"},indent=2))


if __name__=="__main__":
    main()
