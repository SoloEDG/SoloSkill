import sys, warnings, numpy as np
warnings.filterwarnings('ignore')
sys.path.insert(0,'/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-022')
from dptrain.data import synthetic
from dptrain import grads, reference as ref, engine as eng
d=synthetic(n=64,dim=4,classes=5,seed=1); p=grads.init_params(5,4,seed=2).flat()
if __name__=='__main__':
    e=eng.Engine(d,p,eng.EngineConfig(batch=16,sigma=0.0,clip=1.0,seed=3,mode='shard',workers=2))
    plan=e.next_plan()
    recs=[s.record for s in plan.shard(2,0)]
    g,_=grads.per_sample_grads(grads.unflatten(p,5,4), d.x[recs], d.y[recs])
    for i in range(2):
        print(i, 'full', np.sqrt(np.dot(g[i],g[i])), 'part0', np.sqrt(np.dot(g[i,:13],g[i,:13])), 'part1', np.sqrt(np.dot(g[i,13:],g[i,13:])))
    print('sum sq', np.dot(g[0,:13],g[0,:13])+np.dot(g[0,13:],g[0,13:]), 'full sq', np.dot(g[0],g[0]))
