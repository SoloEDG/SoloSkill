import sys, time, tracemalloc, warnings, numpy as np
warnings.filterwarnings('ignore')
sys.path.insert(0, '/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-022')
from dptrain.data import synthetic
from dptrain import grads

d=synthetic(n=2048,dim=32,classes=256,seed=12)
p=grads.init_params(256,32,seed=5)
x=d.x[:128]; y=d.y[:128]

def loop():
    return grads.per_sample_grads(p,x,y)

def vec(chunk=32):
    out=[]
    for s in range(0,128,chunk):
        xx=x[s:s+chunk]; yy=y[s:s+chunk]
        with np.errstate(all='ignore'):
            z=xx@p.w.T+p.b
        m=np.max(z,axis=1,keepdims=True); e=np.exp(z-m); prob=e/e.sum(1,keepdims=True)
        delta=prob.copy(); delta[np.arange(len(yy)),yy]-=1
        gw=np.einsum('bv,bd->bvd',delta,xx)
        g=np.concatenate([gw.reshape(len(yy),-1),delta],axis=1)
        out.append(g)
    return np.concatenate(out)

if __name__=='__main__':
    for f in (loop, lambda: vec(32), lambda: vec(128)):
        f(); ts=[]
        for _ in range(3):
            t=time.perf_counter(); f(); ts.append(time.perf_counter()-t)
        print(getattr(f,'__name__','vec'), 'median %.4f' % sorted(ts)[1])
    tracemalloc.start(); loop(); cur,peak=tracemalloc.get_traced_memory(); tracemalloc.stop()
    print('loop peak MB %.2f' % (peak/1e6))
    tracemalloc.start(); vec(32); cur,peak=tracemalloc.get_traced_memory(); tracemalloc.stop()
    print('vec32 peak MB %.2f' % (peak/1e6))
    tracemalloc.start(); vec(128); cur,peak=tracemalloc.get_traced_memory(); tracemalloc.stop()
    print('vec128 peak MB %.2f' % (peak/1e6))
