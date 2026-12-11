import sys, warnings, numpy as np
warnings.filterwarnings('ignore')
sys.path.insert(0,'/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-022')
from dptrain.data import synthetic
from dptrain import grads, engine as eng, reference as ref
d=synthetic(n=64,dim=4,classes=5,seed=1); p=grads.init_params(5,4,seed=2).flat()
if __name__=='__main__':
    e=eng.Engine(d,p,eng.EngineConfig(batch=16,sigma=0.0,clip=1.0,seed=3,mode='shard',workers=2))
    plan=e.next_plan(); bounds=e._shard_bounds(2); print('bounds',bounds,'size',p.size)
    parts=[]
    for w in range(2):
        recs=[s.record for s in plan.shard(2,w)]
        pl=e._shard_payload(plan, np.asarray(recs), bounds[w][0], bounds[w][1], 1)
        o=eng._shard_worker(pl); parts.append(o['norm_sq'])
        print('w',w,'recs',recs,'part',o['norm_sq'])
    g=np.zeros(16); g[0::2]=parts[0]; g[1::2]=parts[1]
    print('combined sqrt', np.sqrt(g))
    print('dense', ref.dense_sample_norms(plan,p,d,5,4))
