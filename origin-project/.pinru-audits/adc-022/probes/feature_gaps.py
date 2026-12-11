import sys, itertools, warnings, numpy as np
warnings.filterwarnings('ignore')
sys.path.insert(0,'/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-022')
from dptrain.data import synthetic
from dptrain import grads
from dptrain.engine import Engine, EngineConfig
from dptrain.plan import FixedBatchSampler
from dptrain.account import Accountant, epsilon_fixed
from dptrain.merge import merge_sum
from dptrain.types import Contribution

if __name__=='__main__':
    # F1: fixed batch => negative dependence and short last batch
    n,b=100,10
    s=FixedBatchSampler(n,b,seed=1); inc=np.zeros((1000,n),dtype=int)
    for t in range(1000):
        p=s.plan(t); inc[t,list(p.records())]=1
    pair=(inc[:,0]*inc[:,1]).mean(); marg=inc.mean(0)
    print('F1 marginal %.4f pair %.5f independent %.5f' % (marg.mean(), pair, marg[0]*marg[1]))
    s2=FixedBatchSampler(103,16,seed=1); print('F1 epoch sizes', [len(s2.plan(i)) for i in range(7)])
    # F2: parameter container only has w,b (no shared parameter)
    import inspect
    print('F2 Params fields', list(grads.Params.__dataclass_fields__))
    # F4: charge q ignored by epsilon
    a=Accountant(delta=1e-5,sigma=1.0,q_default=0.1); a.charge(0.2); a.charge(0.02)
    print('F4 eps after q=.2 and q=.02:', a.epsilon(), 'fixed q=.1:', epsilon_fixed(0.1,1.0,2,1e-5))
    # F5: duplicate contribution doubles
    c=Contribution(0,0,1,0,2,np.array([1.0,2.0]),2)
    print('F5 duplicate merge', merge_sum([c,c],2).tolist())
    # F6: no calibration entry
    print('F6 has calibrate:', hasattr(Accountant,'calibrate_sigma') or hasattr(Accountant,'calibrate'))
    # F7: one run_step = one ledger entry
    d=synthetic(n=64,dim=4,classes=5,seed=1); p=grads.init_params(5,4,seed=2).flat()
    e=Engine(d,p,EngineConfig(batch=16,sigma=0.0,seed=3))
    for _ in range(4): e.run_step(e.next_plan())
    print('F7 attempted after 4 steps', e.accountant.attempted)
    # M1: legacy load ignores spent epsilon
    e2=Engine(d,p,EngineConfig(batch=16,sigma=0.0,seed=3)); st=e2.load('/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-022/legacy/run-a-v1.npz')
    print('M1 legacy step', st['step'], 'spent', st['spent_epsilon'], 'engine eps after load', e2.accountant.epsilon())
