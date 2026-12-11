import sys,json
sys.path.insert(0,'/work');sys.path.insert(0,'/tmp/blind-review-probes')
from probe import error
from contrastive.engine import Trainer,reference
from contrastive.pairs import synthetic,Pair
from contrastive.state import State
import numpy as np
if __name__=='__main__':
 d=[Pair(p.occurrence,p.left_id,p.right_id,(0.,)*8,p.right) for p in synthetic(1024,8,6,122)]
 for counts in [[1,0,1023],[341,342,341]]:
  sr=State.fresh(8,6,1024,16);sd=State.fresh(8,6,1024,16)
  with Trainer(3) as tr:
   for step in range(3):
    a=reference(sr,d);b=tr.step(sd,d,counts);print(counts,step,json.dumps(error(a,b)),flush=True)
    if step==0:print('reference_bias_gradient_peak',np.max(abs(a[1]['gradients']['left_b1'])), 'distributed',np.max(abs(b[1]['gradients']['left_b1'])),flush=True)
    sr=a[0];sd=b[0]
