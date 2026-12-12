import numpy as np,json,time
x=np.linspace(-1,1,512);y=2*np.exp(-.7*x)+.3;p=np.array([1.,-.2,0.]);start=time.perf_counter();steps=0;lam=1e-3;rejected=0
for i in range(200):
 e=np.exp(p[1]*x);r=p[0]*e+p[2]-y;J=np.array([e,p[0]*x*e,np.ones(len(x))]).T;g=J.T@r
 if max(abs(g))<1e-9:break
 d=np.linalg.solve(J.T@J+lam*np.eye(3),-g);trial=p+d
 if np.sum((trial[0]*np.exp(trial[1]*x)+trial[2]-y)**2)<np.sum(r*r):p=trial;lam=max(1e-14,lam*.3)
 else:lam=min(1e12,lam*10);rejected+=1
 steps+=1
print(json.dumps({'ordinary_dense_step_parameters':p.tolist(),'known_solution':[2.,-.7,.3],'max_parameter_error':float(max(abs(p-[2.,-.7,.3]))),'iterations':steps,'rejected':rejected,'seconds':time.perf_counter()-start,'conclusion':'tiny regression is ordinary linear algebra, not a hard candidate by itself'},indent=2))
