import json
from .engine import Sampler
from .exact import diagnose
if __name__=='__main__':
    s=Sampler();summary=s.run(10100)
    print(json.dumps({'summary':summary,'target':s.model.weights(1),'audit':diagnose(s, (s.step%2, (s.step+1)%2)),'freeze':s.warmup.frozen.__dict__,'sample_head':[x.__dict__ for x in s.collector.samples[:4]]},indent=2))
