from .state import accept_probability

def pairs(n,phase):return tuple((i,i+1) for i in range(phase%2,n-1,2))
def probability(a,b,beta_a,beta_b):
    old=a.mass(beta_a)+b.mass(beta_b);new=b.mass(beta_a)+a.mass(beta_b)
    return accept_probability(new,old)
def exchange(replicas,betas,phase,streams):
    new=list(replicas);events=[]
    for i,j in pairs(len(new),phase):
        p=probability(new[i].energy,new[j].energy,betas[i],betas[j])
        before=(new[i].identity,new[j].identity);taken=streams.get(i,'exchange').random()<p
        if taken:new[i],new[j]=new[j],new[i]
        events.append((i,j,before,taken,p))
    return tuple(new),tuple(events)
