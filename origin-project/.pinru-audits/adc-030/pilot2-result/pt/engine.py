import math
from .density import Model,Cache
from .streams import Streams
from .state import Replica,local
from .proposal import Proposal
from .warmup import Warmup
from .exchange import exchange
from .collect import Collector
class Sampler:
    def __init__(self,model=Model(),betas=(1.0,.25),seed=30,warmup=100,proposal=Proposal(),initial=None):
        if not betas or betas[0]!=1 or any(not math.isfinite(b) or not 0<=b<=1 for b in betas) or any(a<=b for a,b in zip(betas,betas[1:])):raise ValueError('temperature ladder')
        self.model=model;self.betas=tuple(betas);self.cache=Cache(model);self.streams=Streams(seed);self.proposal=proposal;self.warmup=Warmup(len(betas),warmup);self.collector=Collector();self.step=0
        self._frequency_stationary = initial is None and warmup == 0
        self._frequency_signature = (model, self.betas, proposal, self.warmup.current())
        if initial is None:
            initial=[]
            for slot,beta in enumerate(betas):
                u=self.streams.get(slot,'initial').random();c=0
                for x,p in enumerate(model.weights(beta)):
                    c+=p
                    if u<c:initial.append(x);break
        if len(initial)!=len(betas):raise ValueError('initial shape')
        self.replicas=tuple(Replica(i,self.cache.get(x)) for i,x in enumerate(initial))
        if any(not math.isfinite(r.energy.mass(b)) for r,b in zip(self.replicas,betas)):raise ValueError('initial support')
    def advance(self):
        self._frequency_stationary &= self._frequency_signature == (self.model, self.betas, self.proposal, self.warmup.current())
        production=self.warmup.frozen is not None;mix=self.warmup.current();new=[];accepted=[]
        for slot,(r,beta,m) in enumerate(zip(self.replicas,self.betas,mix)):
            x=r.energy.state;y=self.proposal.draw(x,len(self.model.base),m,self.streams.get(slot,'proposal'))
            candidate=self.cache.get(y);q=self.proposal.probability(x,y,len(self.model.base),m);reverse=self.proposal.probability(y,x,len(self.model.base),m)
            updated,taken=local(r,beta,candidate,q,reverse,self.streams.get(slot,'accept').random());new.append(updated);accepted.append(taken)
        self.replicas,swaps=exchange(tuple(new),self.betas,self.step%2,self.streams)
        self.warmup.observe(accepted);self.collector.observe(self.step,self.replicas,self.betas,production)
        self.step+=1
        return {'step':self.step-1,'production':production,'replicas':tuple((r.identity,r.energy.state) for r in self.replicas),'swaps':swaps,'mixtures':mix}
    def run(self,steps):
        if steps<0:raise ValueError('steps')
        for _ in range(steps):self.advance()
        return self.collector.summary(len(self.model.base))

    def cycle_frequency(self, state=0):
        """Exact stationary error at complete two-step cycle endpoints."""
        from .frequency import cycle_frequency
        if not self._frequency_stationary or self._frequency_signature != (self.model,self.betas,self.proposal,self.warmup.current()):
            raise ValueError('requires exact independent initialization, zero warmup and unchanged production kernel')
        return cycle_frequency(self.collector.samples,self.model,self.betas,self.proposal,self.warmup.current(),state)
