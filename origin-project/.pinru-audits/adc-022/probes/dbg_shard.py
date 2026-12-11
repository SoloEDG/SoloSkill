import sys, warnings, numpy as np
warnings.filterwarnings('ignore')
sys.path.insert(0,'/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-022')
from dptrain.data import synthetic
from dptrain import grads, reference as ref
from dptrain.engine import Engine, EngineConfig
d=synthetic(n=64,dim=4,classes=5,seed=1); p=grads.init_params(5,4,seed=2).flat()
def mk(mode,w): return Engine(d,p,EngineConfig(batch=16,sigma=0.0,clip=1.0,seed=3,mode=mode,workers=w))
if __name__ == '__main__':
    a=mk('replica',1); b=mk('shard',2)
    pa=a.next_plan(); pb=b.next_plan()
    ra=a.run_step(pa); rb=b.run_step(pb)
    print('grad diff', np.max(np.abs(ra.grad-rb.grad)))
    print('ref diff a', np.max(np.abs(ra.grad-ref.dense_clipped_mean(pa,p,d,1.0,5,4))))
    print('ref diff b', np.max(np.abs(rb.grad-ref.dense_clipped_mean(pb,p,d,1.0,5,4))))
    print('factors a', ra.clip_factors[:5])
    print('factors b', rb.clip_factors[:5])
    print('batch', ra.batch, rb.batch)
