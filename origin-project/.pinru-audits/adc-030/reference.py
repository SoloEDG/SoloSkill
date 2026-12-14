# coding: utf-8
from fractions import Fraction as F
import itertools,json,pathlib,sys,math
A=pathlib.Path(__file__).resolve().parent;P=A.parent.parent/'adc-030';sys.path.insert(0,str(P))
prior=(1,3,2,1,2,1,2,1);base=(5,2,1,2,4,2,1,2);N=8

def kernel(hold=F(1,10),phase=0):
 ws=[[F(prior[x]*base[x]**p) for x in range(N)] for p in (4,1)];marg=[[v/sum(w) for v in w] for w in ws];local=[]
 for w in ws:
  rows=[]
  for x in range(N):
   r=[F(0)]*N
   for y in range(N):
    q=hold*int(x==y)+(1-hold)*(F(1,4*N)+F(3,8)*int((y-x)%N in (1,N-1)))
    a=min(F(1),w[y]/w[x]);r[y]+=q*a;r[x]+=q*(1-a)
   rows.append(r)
  local.append(rows)
 states=tuple(itertools.product(range(N),repeat=2));pi=[marg[0][x]*marg[1][y] for x,y in states];rows=[]
 for a,b in states:
  row=[F(0)]*64
  for x,y in states:
   mass=local[0][a][x]*local[1][b][y];p=min(F(1),F(base[y]**3,base[x]**3)) if phase==0 else F(0)
   row[y*N+x]+=mass*p;row[x*N+y]+=mass*(1-p)
  rows.append(row)
 return pi,rows
if __name__=='__main__':
 from pt import Sampler,Proposal
 from pt.exact import joint,audit
 pi,ref=kernel();s=Sampler(warmup=0);_,p,k=joint(s.model,s.betas,s.proposal,s.warmup.current())
 error=max(abs(float(ref[i][j])-k[i][j]) for i in range(64) for j in range(64));stat=max(abs(sum(pi[i]*ref[i][j] for i in range(64))-pi[j]) for j in range(64))
 print(json.dumps({'matrix_reference':'independent rational construction','max_entry_error':error,'stationary_exact':str(stat),'current_audit':audit(p,k)}))
 pi,k0=kernel(F(9,10),0);_,k1=kernel(F(9,10),1);pi=[float(x) for x in pi];k0=[[float(x) for x in row] for row in k0];k1=[[float(x) for x in row] for row in k1]
 cycle=[[math.fsum(k0[i][z]*k1[z][j] for z in range(64)) for j in range(64)] for i in range(64)]
 obs=[1. if i//8==0 else 0. for i in range(64)];mean=math.fsum(p*x for p,x in zip(pi,obs));f=[x-mean for x in obs];v=f[:];n=512;var=n*math.fsum(p*x*x for p,x in zip(pi,f))
 for lag in range(1,n):
  v=[math.fsum(p*x for p,x in zip(row,v)) for row in cycle];var+=2*(n-lag)*math.fsum(p*x*y for p,x,y in zip(pi,f,v))
 variance=var/n**2;iid=mean*(1-mean)/n
 print(json.dumps({'observation':'cold state0 at two-step cycle end','samples':n,'hold':.9,'mean':mean,'exact_finite_mean_variance':variance,'independence_variance':iid,'stderr_ratio':math.sqrt(variance/iid),'method':'pure-Python fsum finite-lag covariance from independent rational cycle; no BLAS'}))
