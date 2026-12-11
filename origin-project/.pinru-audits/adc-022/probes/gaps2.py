import sys, warnings, numpy as np
warnings.filterwarnings('ignore')
sys.path.insert(0,'/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-022')
from dptrain.data import synthetic
from dptrain import grads, noise
from dptrain.engine import Engine, EngineConfig, InjectedFailure

d=synthetic(n=512,dim=8,classes=16,seed=8)
p=grads.init_params(16,8,seed=7).flat()

def engine(**kw):
    base=dict(batch=64,lr=0.5,sigma=0.1,clip=1.0,seed=7)
    base.update(kw)
    return Engine(d,p,EngineConfig(**base))

if __name__ == '__main__':
    e=engine(); plans=[e.next_plan() for _ in range(9)]
    n0=noise.noise_vector(7, plans[0].local_step, 20)
    n8=noise.noise_vector(7, plans[8].local_step, 20)
    print('epoch0 local_step',plans[0].local_step,'epoch1 local_step',plans[8].local_step,'noise equal:',np.array_equal(n0,n8))
    e=engine(sigma=0.1); r=e.run_step(e.next_plan())
    emp=float(np.std(r.noise*0.1))
    print('empirical noise std %.6f expected_sum %.6f expected_mean %.6f' % (emp,0.1,0.1/64))
    def run(workers=1):
        e=engine(workers=workers)
        return np.array([e.run_step(e.next_plan()).update for _ in range(3)])
    print('workers3 maxdiff %.3e' % np.max(np.abs(run(3)-run(1))))
    a=engine(); ups=[]
    for _ in range(5): ups.append(a.run_step(a.next_plan()).update)
    a.save('/tmp/adc022-resume.npz')
    b=engine(); b.load('/tmp/adc022-resume.npz')
    rb=b.run_step(b.next_plan())
    print('resume step', rb.step, 'next update diff vs uninterrupted step4 %.3e' % np.max(np.abs(rb.update-ups[4])))
    f=engine(); before_params=f.optimizer.params.copy(); before_eps=f.accountant.epsilon()
    try: f.run_step(f.next_plan(), failpoint='after_apply')
    except InjectedFailure: pass
    print('after failure attempted', f.accountant.attempted, 'eps %.4f -> %.4f params changed %s' % (before_eps, f.accountant.epsilon(), not np.array_equal(before_params,f.optimizer.params)))
