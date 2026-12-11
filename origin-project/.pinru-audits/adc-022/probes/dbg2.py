import sys, warnings, numpy as np
warnings.filterwarnings('ignore')
sys.path.insert(0,'/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-022')
from dptrain.data import synthetic
from dptrain import grads, reference as ref, norms
from dptrain.engine import Engine, EngineConfig
d=synthetic(n=64,dim=4,classes=5,seed=1); p=grads.init_params(5,4,seed=2).flat()
if __name__=='__main__':
    b=Engine(d,p,EngineConfig(batch=16,sigma=0.0,clip=1.0,seed=3,mode='shard',workers=2))
    pb=b.next_plan(); rb=b.run_step(pb)
    n=ref.dense_sample_norms(pb,p,d,5,4)
    f=np.where(n<=1.0,1.0,1.0/n)
    print('dense factors', f)
    print('shard factors', rb.clip_factors)
    print('max factor diff', np.max(np.abs(f-rb.clip_factors)))
    print('ref grad', ref.dense_clipped_mean(pb,p,d,1.0,5,4)[:6])
    print('shard grad', rb.grad[:6])
