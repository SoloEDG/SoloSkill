from dataclasses import dataclass,replace
import math
@dataclass(frozen=True)
class Replica:
    identity:int
    energy:object
    accepted:int=0
    attempted:int=0

def accept_probability(log_new,log_old,log_forward=0.0,log_reverse=0.0):
    if log_new==-math.inf:return 0.0
    if log_old==-math.inf:return 1.0
    delta=log_new-log_old+log_reverse-log_forward
    if math.isnan(delta):raise ValueError('invalid acceptance ratio')
    return 1.0 if delta>=0 else math.exp(delta)

def local(replica,beta,candidate,forward,reverse,u):
    if not 0<=u<1 or forward<=0 or reverse<0:raise ValueError('acceptance input')
    probability=accept_probability(candidate.mass(beta),replica.energy.mass(beta),math.log(forward),math.log(reverse) if reverse else -math.inf)
    taken=u<probability
    return replace(replica,energy=candidate if taken else replica.energy,attempted=replica.attempted+1,accepted=replica.accepted+int(taken)),taken
