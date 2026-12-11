import sys, os, warnings, numpy as np
warnings.filterwarnings('ignore')
sys.path.insert(0,'/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-022')
from dptrain.data import synthetic
from dptrain import grads
from dptrain.process_engine import ProcessEngine, ProcConfig

d=synthetic(n=256,dim=8,classes=16,seed=8); p=grads.init_params(16,8,seed=7).flat()

def run(steps, workers=2, save=None, load=None, load_workers=None, kill=None, beta=0.9):
    cfg=ProcConfig(batch=64,workers=workers,sigma=0.0,clip=1.0,lr=0.5,beta=beta,seed=7)
    e=ProcessEngine(d,p,cfg)
    try:
        if load: e.load(load, workers=load_workers)
        for i in range(steps):
            if kill and i==kill[0]: e.kill_worker(kill[1])
            plan=e.sampler.plan(e.step)
            e.run_step(plan)
        if save: e.save(save)
        return e.params.copy(), e.step, e.accountant.attempted, e.version
    finally:
        e.close()

if __name__=='__main__':
    a=run(4,2,beta=0.9)
    b=run(2,4,save='/tmp/adc022-proc.ck',beta=0.9)
    c=run(2,3,load='/tmp/adc022-proc.ck',load_workers=3,beta=0.9)
    print('continuous step/attempted',a[1],a[2],'loaded',c[1],c[2])
    print('resume 4->3 maxdiff', np.max(np.abs(a[0]-c[0])))
    k=run(3,2,kill=(1,0),beta=0.9)
    n=run(3,2,beta=0.9)
    print('kill-retry maxdiff', np.max(np.abs(k[0]-n[0])), 'attempted', k[2], n[2], 'version', k[3], n[3])
