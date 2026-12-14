"""Explicit finite-state transitions of the actual ordered local/swap sweep."""
import itertools,math
from .state import accept_probability
from .exchange import probability,pairs

def local_matrix(model,beta,proposal,mix):
    n=len(model.base);rows=[]
    for x in range(n):
        row=[0.0]*n
        for y in range(n):
            q=proposal.probability(x,y,n,mix);r=proposal.probability(y,x,n,mix)
            a=accept_probability(model.energy(y).mass(beta),model.energy(x).mass(beta),math.log(q),math.log(r))
            row[y]+=q*a;row[x]+=q*(1-a)
        rows.append(tuple(row))
    return tuple(rows)

def joint(model,betas,proposal,mixtures,phase=0,max_states=1024):
    n=len(model.base);size=n**len(betas)
    if size>max_states:raise ValueError('joint state limit')
    states=tuple(itertools.product(range(n),repeat=len(betas)));index={s:i for i,s in enumerate(states)}
    locals_=[local_matrix(model,b,proposal,m) for b,m in zip(betas,mixtures)]
    marg=[model.weights(b) for b in betas];target=tuple(math.prod(marg[i][x] for i,x in enumerate(s)) for s in states)
    matrix=[]
    for before in states:
        distribution={after:math.prod(locals_[i][x][after[i]] for i,x in enumerate(before)) for after in states}
        for a,b in pairs(len(betas),phase):
            updated={}
            for s,mass in distribution.items():
                p=probability(model.energy(s[a]),model.energy(s[b]),betas[a],betas[b]);sw=list(s);sw[a],sw[b]=sw[b],sw[a];sw=tuple(sw)
                updated[s]=updated.get(s,0)+mass*(1-p);updated[sw]=updated.get(sw,0)+mass*p
            distribution=updated
        row=[0.0]*size
        for s,mass in distribution.items():row[index[s]]+=mass
        matrix.append(tuple(row))
    return states,target,tuple(matrix)

def audit(target,matrix,tolerance=1e-12):
    n=len(target)
    if len(matrix)!=n or any(len(r)!=n for r in matrix):raise ValueError('matrix shape')
    row=max(abs(math.fsum(r)-1) for r in matrix)
    flow=max(abs(target[i]*matrix[i][j]-target[j]*matrix[j][i]) for i in range(n) for j in range(n))
    stationary=max(abs(math.fsum(target[i]*matrix[i][j] for i in range(n))-target[j]) for j in range(n))
    return {'row_error':row,'balance_error':flow,'stationarity_error':stationary,'passed':row<=tolerance and stationary<=tolerance}
