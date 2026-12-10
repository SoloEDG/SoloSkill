import sys,json
from pathlib import Path
a=Path(__file__).resolve().parent
sys.path.insert(0,str(a.parents[1]/'adc-019'))
from gaussian import *
rows=[dict(id='a',x=[1.,1.],y=2.,precision=1.),dict(id='b',x=[1.,-1.],y=0.,precision=1.)]
p=fit(rows)
cases={'ordinary_posterior':p,'ordinary_prediction':predict(p,[1.,0.]),
       'marginal_variance_only_counterexample':{'covariance':[[1.,.9],[.9,1.]],'contrast':[1.,-1.],'independent_variance':2.,'joint_variance':.2},
       'shared_noise_observations':{'features':[[1.],[1.]],'responses':[1.,1.],'covariance':[[1.,.9],[.9,1.]],'baseline_independent_mean':fit([dict(id=str(i),x=[1.],y=1.,precision=1.) for i in range(2)])['mean'],'correct_correlated_mean':2/(1.9+2)},
       'round2_scope':'analytic small-input causal counterexamples, no complete alternate extension implementation'}
for name,obj in [('column_record',{'column':0,'values':[1.,2.]}),('correlated_noise_record',dict(rows[0],covariance=[[1.,.9],[.9,1.]]))]:
 try:Reader().feed((json.dumps(obj)+chr(10)).encode(),True)
 except Exception as e:cases[name]={'observed_error':str(e)}
(a/'probes.json').write_text(json.dumps(cases,indent=2))
print(json.dumps(cases,indent=2))
