import sys, time, warnings, numpy as np
warnings.filterwarnings('ignore')
sys.path.insert(0,'/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-022')
from dptrain.account import rdp_vector, epsilon_from_rdp, epsilon_fixed
from dptrain import noise

def t(fn, n=5):
    xs=[]
    for _ in range(n):
        a=time.perf_counter(); fn(); xs.append(time.perf_counter()-a)
    return sorted(xs)[n//2]*1000

N=2048; steps=1000
def poisson_plan():
    for s in range(steps):
        g=np.random.Generator(np.random.PCG64(np.random.SeedSequence([7,s])))
        inc=g.random(N)<0.1
if __name__=='__main__':
    print('poisson plan 1000x2048 ms', t(poisson_plan,3))
    print('noise 1000x2048 ms', t(lambda: [noise.noise_vector(7,s,2048) for s in range(steps)],3))
    rv=rdp_vector(0.1,1.1)
    print('rdp vector ms', t(lambda: rdp_vector(0.1,1.1)))
    def eps_many():
        for i in range(10000):
            epsilon_from_rdp(rv, 1e-5)
    print('10k eps ms', t(eps_many,3))
    def calib():
        lo,hi=0.1,10.0
        for _ in range(50):
            mid=(lo+hi)/2
            e=epsilon_fixed(0.1,mid,1000,1e-5)
            if e>2.0: lo=mid
            else: hi=mid
    print('calib 50 iters ms', t(calib,3))
