import json
from . import Engine, Nonlinear

e = Engine(Nonlinear(q=10,r=1),n=2000,lag=4)
for t,y in enumerate([1.,2.,None,4.,3.,8.,5.,2.]):
    row=e.step(t,y)
    row['smooth']=e.smoother.summary(min(t,3))
    print(json.dumps(row))
