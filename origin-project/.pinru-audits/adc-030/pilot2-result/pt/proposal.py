from dataclasses import dataclass
import math
@dataclass(frozen=True)
class Proposal:
    clockwise:float=0.5
    hold:float=0.1
    def __post_init__(self):
        if not 0<self.clockwise<1 or not 0<=self.hold<1:raise ValueError('proposal probability')
    def probability(self,x,y,n,global_mix):
        if not 0<global_mix<1:raise ValueError('mixture')
        local=self.clockwise*int(y==(x+1)%n)+(1-self.clockwise)*int(y==(x-1)%n)
        return self.hold*int(x==y)+(1-self.hold)*(global_mix/n+(1-global_mix)*local)
    def draw(self,x,n,global_mix,rng):
        if rng.random()<self.hold:return x
        if rng.random()<global_mix:return rng.randrange(n)
        return (x+(1 if rng.random()<self.clockwise else -1))%n
