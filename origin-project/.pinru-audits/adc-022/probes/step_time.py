import sys,time,warnings,numpy as np
warnings.filterwarnings('ignore')
sys.path.insert(0,'/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-022')
from dptrain.data import synthetic
from dptrain import grads
from dptrain.engine import Engine, EngineConfig
d=synthetic(n=512,dim=8,classes=16,seed=8); p=grads.init_params(16,8,seed=7).flat()
if __name__=='__main__':
    for mode,w in (('replica',1),('replica',2),('replica',4),('shard',2),('shard',4)):
        e=Engine(d,p,EngineConfig(batch=64,sigma=0.0,seed=7,mode=mode,workers=w))
        plan=e.next_plan(); e.run_step(plan)
        t=time.perf_counter()
        for _ in range(3):
            plan=e.next_plan(); e.run_step(plan)
        print(mode,w,'%.1f ms/step' % ((time.perf_counter()-t)/3*1000))
