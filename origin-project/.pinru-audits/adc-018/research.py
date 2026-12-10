# coding: utf-8
import json
import math
from pathlib import Path
from reference import *
from masslab import Reader
audit=Path(__file__).resolve().parent
row=fixture(3,2)
results={}
def attempt(fn):
    try:return {'result':fn(),'error':None}
    except Exception as e:return {'result':None,'error':str(e)}
results['baseline_unequal']=attempt(lambda:solve([[0,2],[2,0]],[.5,.5],[.75,.75]))
results['baseline_sparse']=attempt(lambda:solve([[0,math.inf],[math.inf,0]],[.5,.5],[.5,.5]))
results['baseline_hierarchy']=attempt(lambda:Reader().feed((json.dumps({'library':{},'source':{},'target':{}})+chr(10)).encode(),True))
results['baseline_coordinates']=attempt(lambda:Reader().feed(b'%%MatrixMarket matrix coordinate real general'+bytes([10]),True))
results['baseline_csv']=attempt(lambda:Reader().feed(b'id,x,y'+bytes([10])+b'a,0,1'+bytes([10]),True))
ordinary=evaluate(row)
results['baseline_outputs']=list(ordinary)
results['pairwise_same_measure']=evaluate(dict(row,y=row['x'],b=row['a']))['value']
results['debiased_same_measure']=debias(dict(row,y=row['x'],b=row['a']))
results['relaxed_unequal']=relaxed([[0,2],[2,0]],[.5,.5],[.75,.75])
results['partial']=partial([[0,2],[2,0]],[.5,.5],[.5,.5],.7)
results['sparse_feasible']=sparse([[0,2],[2,0]],[.5,.5],[.5,.5],{(0,0),(1,1)})
# Two causal rounds identify independent-normalization loss and splitting bias.
p=evaluate(row)['plan']
classes=[0,0,1]
results['label_target_sums']=[sum(r) for r in labels(row)]
split=dict(row,x=[row['x'][0],row['x'][0],*row['x'][1:]],a=[row['a'][0]/2,row['a'][0]/2,*row['a'][1:]])
results['information_split']=[information(row),information(split)]
results['raw_entropy_split']=[-math.fsum(v*math.log(v) for line in evaluate(item)['plan'] for v in line if v) for item in [row,split]]
results['global_vs_local']=[evaluate(fixture(4,4))['value'],evaluate(fixture(2,2))['value']]
results['cycle']=attempt(lambda:hierarchical('a',{'a':{'children':[['a',1.]]}}))
results['duplicate_coordinate']=coordinate('1 1 1'+chr(10)+'1 1 2'+chr(10),1,1)
results['quoted_csv']=csv_table('"id","value"'+chr(13)+chr(10)+'"a,b","1"'+chr(13)+chr(10))
(audit/'probes.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
print(json.dumps(results,ensure_ascii=False,indent=2))
