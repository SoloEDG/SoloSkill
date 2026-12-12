"""Independent small-model references, no particle implementation calls."""
import itertools
import numpy as np

def finite_paths(prior,transition,emission,observations):
    prior,transition,emission=map(np.asarray,(prior,transition,emission))
    paths=[]; masses=[]
    for path in itertools.product(range(len(prior)),repeat=len(observations)):
        p=float(prior[path[0]])
        for t,(state,y) in enumerate(zip(path,observations)):
            if t:p*=transition[path[t-1],state]
            if y is not None:p*=emission[state,y]
        paths.append(path);masses.append(p)
    masses=np.asarray(masses);z=masses.sum()
    if z==0:return {'valid':False,'evidence':0.}
    paths=np.asarray(paths);w=masses/z
    return {'valid':True,'evidence':float(z),'means':w@paths,'second':w@(paths*paths)}

def kalman(observations,a=.9,q=.4,r=.7,mean=0.,variance=1.):
    out=[]
    for t,y in enumerate(observations):
        if t:mean,variance=a*mean,a*a*variance+q
        if y is not None:
            innovation=variance+r;gain=variance/innovation
            mean+=gain*(y-mean);variance*=1-gain
        out.append((mean,variance))
    return np.asarray(out)
