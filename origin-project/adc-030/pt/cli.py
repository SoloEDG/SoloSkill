import json
from .engine import Sampler
from .exact import joint,audit
if __name__=='__main__':
    s=Sampler();summary=s.run(10100);states,target,matrix=joint(s.model,s.betas,s.proposal,s.warmup.current())
    print(json.dumps({'summary':summary,'target':s.model.weights(1),'audit':audit(target,matrix),'freeze':s.warmup.frozen.__dict__,'sample_head':[x.__dict__ for x in s.collector.samples[:4]]},indent=2))
