"""Independent Autograd plus finite differences for smooth double vector loss."""
import json,subprocess
from pathlib import Path
import autograd.numpy as np
from autograd import grad
P=Path(__file__).resolve().parents[1]
def loss(x):return np.sum(np.tanh(x[::2])**2)
maximum=0;fd_error=0
for n in [1,2,7,32,257]:
 x=np.sin(np.arange(n)*.1)*.2;expected=grad(loss)(x)
 for mode in [[],['recompute']]:
  result=json.loads(subprocess.check_output([str(P/'build/demo'),str(n)]+mode))
  maximum=max(maximum,float(np.max(np.abs(expected-np.array(result['gradient'])))))
  assert abs(result['loss']-float(loss(x)))<1e-10
  for i in range(n):
   a=x.copy();b=x.copy();a[i]+=1e-6;b[i]-=1e-6
   fd_error=max(fd_error,abs((loss(a)-loss(b))/2e-6-expected[i]))
assert maximum<1e-10 and fd_error<1e-7
print(json.dumps({'framework':'Autograd1.8.0','sizes':[1,2,7,32,257],'engine_max_error':maximum,'finite_difference_max_error':fd_error,'epsilon':1e-6}))
