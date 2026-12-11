import sys, warnings, numpy as np
warnings.filterwarnings('ignore')
sys.path.insert(0,'/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-022')
from dptrain.data import synthetic
from dptrain import grads, reference as ref, engine as eng
d=synthetic(n=64,dim=4,classes=5,seed=1); p=grads.init_params(5,4,seed=2).flat()
def part(records, start, stop):
    return eng._shard_worker(dict(records=np.asarray(records,dtype=np.int64),params=p,x=d.x,y=d.y,classes=5,dim=4,clip=1.0,start=start,stop=stop,phase=1,factors=None,seed=3,key=0,size=p.size,sigma=0.0))
if __name__=='__main__':
    e=eng.Engine(d,p,eng.EngineConfig(batch=16,sigma=0.0,clip=1.0,seed=3,mode='shard',workers=2))
    plan=e.next_plan(); print('records', plan.records())
    o0=part([s.record for s in plan.shard(2,0)],0,13)['norm_sq']
    o1=part([s.record for s in plan.shard(2,1)],13,25)['norm_sq']
    g=np.zeros(16)
    g[0::2]=o0; g[1::2]=o1
    print('norm sq from shards', np.sqrt(g))
    print('dense', ref.dense_sample_norms(plan,p,d,5,4))
