import ctypes
from decimal import Decimal as D, localcontext
import itertools
import json
import math
from pathlib import Path
import random

from alignlab.kernel import align

here = Path(__file__).resolve().parent
lib = ctypes.CDLL(str(here/"hvp-native.dylib"))
hvp = lib.hvp_probe
pdouble = ctypes.POINTER(ctypes.c_double)
hvp.argtypes = [pdouble,pdouble,ctypes.c_size_t,ctypes.c_size_t,
                ctypes.POINTER(ctypes.c_size_t),ctypes.c_size_t,pdouble]
hvp.restype = ctypes.c_int
native_dual = lib.hvp_dual_probe
native_dual.argtypes = hvp.argtypes
native_dual.restype = ctypes.c_int
NEG = D("-Infinity")


def native(logits, direction, labels, fn=hvp):
    n, v = len(logits), len(logits[0])
    x = (ctypes.c_double*(n*v))(*(q for r in logits for q in r))
    z = (ctypes.c_double*(n*v))(*(q for r in direction for q in r))
    y = (ctypes.c_size_t*len(labels))(*labels)
    result = (ctypes.c_double*(n*v))()
    status = fn(x,z,n,v,y,len(labels),result)
    return status, tuple(result)


def decimal_rows(rows):
    return tuple(tuple(D.from_float(float(item)) for item in row) for row in rows)


def local(rows, vectors):
    probabilities, direction = [], []
    for row, vector in zip(rows,vectors):
        peak = max(row)
        scores = [(s-peak).exp() for s in row]
        norm = sum(scores)
        p = [s/norm for s in scores]
        mu = sum(s*d for s,d in zip(p,vector))
        probabilities.append(p)
        direction.append([v-mu for v in vector])
    return probabilities, direction


def full_paths(rows, vectors, label):
    rows, vectors = decimal_rows(rows), decimal_rows(vectors)
    p,p_log_dot = local(rows,vectors)
    paths,log_weights,dots = [],[],[]
    n,v = len(rows),len(rows[0])
    for path in itertools.product(range(v),repeat=n):
        collapsed = tuple(k for t,k in enumerate(path)
                          if k and (not t or k!=path[t-1]))
        if collapsed==label:
            paths.append(path)
            log_weights.append(sum(rows[t][k] for t,k in enumerate(path)))
            dots.append(sum(vectors[t][k] for t,k in enumerate(path)))
    if not log_weights:
        return tuple(D(0) for _ in range(n*v))
    peak = max(log_weights)
    masses = [(s-peak).exp() for s in log_weights]
    norm = sum(masses)
    mean = sum(w*d for w,d in zip(masses,dots))/norm
    return tuple(p[t][k]*p_log_dot[t][k] -
                 sum(w*(d-mean) for path,w,d in zip(paths,masses,dots) if path[t]==k)/norm
                 for t in range(n) for k in range(v))


def dual(rows, vectors, label):
    """Differentiate normalized emission log probabilities and both recurrences."""
    rows,vectors = decimal_rows(rows),decimal_rows(vectors)
    probabilities, dlog = local(rows,vectors)
    states = (0,*(x for y in label for x in (y,0)))
    n,v,s = len(rows),len(rows[0]),len(states)

    def merge(options):
        options=[(w,d) for w,d in options if w!=NEG]
        if not options:
            return NEG,D(0)
        peak=max(x for x,_ in options)
        weights=[(x-peak).exp() for x,_ in options]
        norm=sum(weights)
        return peak+norm.ln(),sum(w*d for w,(_,d) in zip(weights,options))/norm

    def extend(value,t,k):
        return value[0]+logp[t][k],value[1]+dlog[t][k]

    logp=[]
    for row in rows:
        top=max(row)
        z=sum((x-top).exp() for x in row).ln()
        logp.append([x-top-z for x in row])
    skip=lambda j: j>=2 and states[j]!=0 and states[j]!=states[j-2]
    first=[(NEG,D(0))]*s
    first[0]=extend((D(0),D(0)),0,0)
    if s>1: first[1]=extend((D(0),D(0)),0,states[1])
    alphas=[first]
    for t in range(1,n):
        prev=alphas[-1]
        alphas.append([extend(merge([prev[j]]+([prev[j-1]] if j else [])+
                                    ([prev[j-2]] if skip(j) else [])),t,k)
                       for j,k in enumerate(states)])
    total,dtotal=merge(alphas[-1][-min(2,s):])
    if total==NEG: return tuple(D(0) for _ in range(n*v))
    beta=[(NEG,D(0))]*s
    beta[-min(2,s):]=[(D(0),D(0))]*min(2,s)
    results=[]
    for t in range(n-1,-1,-1):
        qdot=[D(0)]*v
        for j,k in enumerate(states):
            a,ad=alphas[t][j]
            b,bd=beta[j]
            if a!=NEG and b!=NEG:
                qdot[k]+=(a+b-total).exp()*(ad+bd-dtotal)
        results.append(tuple(probabilities[t][k]*dlog[t][k]-qdot[k] for k in range(v)))
        beta=[merge(extend(beta[i],t,states[i])
                    for i in range(j,min(s,j+3)) if i!=j+2 or skip(i))
              for j in range(s)]
    return tuple(x for row in reversed(results) for x in row)


def difference(logits, vectors, label, epsilon):
    def shift(sign):
        return [[x+sign*epsilon*d for x,d in zip(row,dr)] for row,dr in zip(logits,vectors)]
    plus = align(shift(1),label)
    minus = align(shift(-1),label)
    return tuple((a-b)/(2*epsilon) for p,q in zip(plus.gradient,minus.gradient)
                 for a,b in zip(p,q))


def run():
    with localcontext() as context:
        context.prec=430
        common=float(2**70)
        equal=((common,common,common),)*5
        vectors=((0.,1.,0.),*((0.,0.,0.),)*4)
        repeat=(1,1)
        saturated=((0.,80.),)
        sv=((0.,1.),)
        fmax=float.fromhex("0x1.fffffffffffffp+1023")
        overflow=((fmax,-fmax,-fmax),)*5
        cases=[("common-offset",equal,vectors,repeat),("saturated",saturated,sv,(1,)),
               ("overflow-loss",overflow,vectors,repeat)]
        for name,x,d,y in cases:
            ref=full_paths(x,d,y)
            independent=dual(x,d,y)
            assert max(abs(a-b) for a,b in zip(ref,independent))<D("1e-35")
            status, result = native(x,d,y)
            _, dual_result=native(x,d,y,native_dual)
            error=max(abs(float(a)-b) for obtained in (result,dual_result) for a,b in zip(ref,obtained))
            fd=difference(x,d,y,2**-16)
            assert status==0 and error < 1e-12
            if name=="saturated":
                assert all(abs(a-b)/abs(a)<1e-13 for response in (result,dual_result) for a,b in zip(map(float,ref),response))
                assert fd[1]==0
            baseline=align(x,y)
            print(json.dumps(dict(case=name,feasible=baseline.feasible,
                      baseline_loss=baseline.loss if math.isfinite(baseline.loss) else "infinite",
                      result=result,dual_result=dual_result,centered_difference=fd,error=error)))
        rnd = random.Random(17)
        maximum = 0.
        gauge = 0.
        for _ in range(70):
            n = rnd.randint(3,8)
            v = rnd.randint(2,4)
            y = tuple(rnd.randint(1,v-1) for _ in range(rnd.randint(0,4)))
            x = tuple(tuple(rnd.randrange(-12,13)/4 for _ in range(v)) for _ in range(n))
            z = tuple(tuple(rnd.randrange(-8,9)/8 for _ in range(v)) for _ in range(n))
            expected=dual(x,z,y)
            for mode in (hvp,native_dual):
                _, obtained = native(x,z,y,mode)
                maximum=max(maximum, max(abs(a-float(b)) for a,b in zip(obtained,expected)))
            _, gauged = native(x,tuple(tuple(rnd.uniform(-1,1) for _ in range(1))*v for _ in range(n)),y)
            gauge=max(gauge,max(map(abs,gauged)))
        assert gauge==0 and maximum<1e-12
        print(json.dumps(dict(case="fixed-seed-diverse",sample_count=70,max_error=maximum,gauge=gauge)))


if __name__=="__main__":
    run()
