# coding: utf-8
import json,math,sys,time,statistics
from pathlib import Path
a=Path(__file__).resolve().parent
sys.path.insert(0,str(a.parents[1]/'adc-019'))
from gaussian import posterior,predict
from fractions import Fraction as F

def timed(fn):
 clocks=[]
 for _ in range(3):
  s=time.perf_counter_ns();v=fn();clocks.append(time.perf_counter_ns()-s)
 return {'value':v,'times_ns':clocks,'median_ns':statistics.median(clocks)}
def g2():
 # Prior W~N(0,1), Y|W~N(W,1), observed Y in [0,1].
 scale=math.sqrt(2);u=1/scale
 phi=lambda z:math.exp(-z*z/2)/math.sqrt(2*math.pi)
 p=(1+math.erf(u/math.sqrt(2)))/2-.5
 mean_y=scale*(phi(0)-phi(u))/p
 var_y=2*(1-u*phi(u)/p-((phi(0)-phi(u))/p)**2)
 return {'mean':mean_y/2,'variance':.5+var_y/4,'event_probability':p}
def g3():
 # Prior identity, observation w0+w1=1 exactly.
 return {'mean':[.5,.5],'covariance':[[.5,-.5],[-.5,.5]],'constraint_variance':0.}
def f3():
 # Unobserved feature X is 0 or 2 with equal prior; y=1, noise variance1.
 xs=[0.,2.]
 scores=[.5/math.sqrt(2*math.pi*(1+x*x))*math.exp(-.5/(1+x*x)) for x in xs]
 weights=[s/sum(scores) for s in scores]
 means=[0.,.4];variances=[1.,.2]
 mean=sum(p*m for p,m in zip(weights,means))
 variance=sum(p*(v+m*m) for p,v,m in zip(weights,variances,means))-mean*mean
 return {'posterior_feature_weights':weights,'mean':mean,'variance':variance}
def f5():
 aa=[[1.,1.],[1.,1.+1e-12]]
 model=posterior(aa,[0.,0.])
 x=[1.,1.+1e-8]
 actual=predict(model,x)['latent_variance']
 # The exact rational value for the actual input float matrix/vector.
 av=[[F(v) for v in row] for row in aa];z=[F(v) for v in x]
 det=av[0][0]*av[1][1]-av[0][1]*av[1][0]
 exact=(av[1][1]*z[0]**2-2*av[0][1]*z[0]*z[1]+av[0][0]*z[1]**2)/det
 return {'full_covariance_variance':actual,'exact_float_input_variance':float(exact),'absolute_error':abs(actual-float(exact))}
out={'G2_truncation':timed(g2),'G3_degenerate':timed(g3),'F3_mixture':timed(f3),'F5_cancellation':timed(f5)}
(a/'review-numeric-preflight.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
