import sys,tracemalloc,json
from pathlib import Path
sys.path.insert(0,'/work' if Path('/work/contrastive').is_dir() else str(Path(__file__).resolve().parents[2]/'adc-021'))
import numpy as np
from contrastive.engine import Trainer,reference
from contrastive.state import State
from contrastive.pairs import synthetic
from benchmarks.fixtures import entity_graph
from oracles import graph_fixture,graph_reference

def main():
 out={}
 s=State.fresh();x,y,e=graph_fixture();oracle,loss,_=graph_reference(s,x,y,e)
 with Trainer(3) as tr:
  got,r=tr.step(s,entity_graph(),[1,0,1535])
  out['R01']={'baseline_occurrence_loss':r['loss'],'entity_graph_reference_loss':loss,'parameter_max_difference':max(float(np.max(np.abs(oracle.params[k]-got.params[k]))) for k in s.params),'observation':'baseline occurrence workflow runs but optimizes a different target; not just a missing flag'}
 s=State.fresh(8,6,1024,16);data=synthetic(1024,8,6,122)
 with Trainer(3) as tr:
  tr.step(s,data,[1,0,1023]);raw=[]
  for repeat in range(5):
   tracemalloc.start();_,r=tr.step(s,data,[1,0,1023]);peak=tracemalloc.get_traced_memory()[1];tracemalloc.stop()
   raw.append({'round':repeat,'parent_peak':peak,'worker_peaks':r['worker_traced_peak_bytes'],'loss':r['loss']})
  out['R02']={'raw':raw,'budget':5548984,'observation':'same complete negative set and exact model; current full-cache workflow exceeds measured small-batch envelope'}
 print(json.dumps(out,indent=2))
if __name__=='__main__':main()
