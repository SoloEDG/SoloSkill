import sys, warnings, numpy as np
warnings.filterwarnings('ignore')
sys.path.insert(0, '/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-022')
from dptrain.data import synthetic
from dptrain import grads
from dptrain.engine import Engine, EngineConfig

d=synthetic(n=512,dim=8,classes=16,seed=8)
p=grads.init_params(16,8,seed=7).flat()

def run(chunk_size=0, workers=1, steps=4, mode='replica', sigma=0.0, batch=64):
    e=Engine(d,p,EngineConfig(batch=batch,lr=0.5,sigma=sigma,clip=1.0,seed=7,chunk_size=chunk_size,mode=mode,workers=workers))
    ups=[]
    for _ in range(steps):
        plan=e.next_plan(); r=e.run_step(plan); ups.append(r.update)
    return np.array(ups)

if __name__ == '__main__':
    base=run(0,1)
    for c in (1,3,7):
        u=run(c,1); print('chunks',c,'maxdiff %.3e' % np.max(np.abs(u-base)))
    for w in (2,3,4):
        u=run(0,w); print('workers',w,'maxdiff %.3e' % np.max(np.abs(u-base)))
    u1=run(0,1,2,'replica'); u2=run(0,2,2,'shard'); u3=run(0,1,2,'shard')
    print('shard2 vs single %.3e' % np.max(np.abs(u1-u2)))
    print('shard1 vs single %.3e' % np.max(np.abs(u1-u3)))
