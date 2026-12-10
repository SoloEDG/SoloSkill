# coding: utf-8
import json
import math
from pathlib import Path
from reference import *
r=fixture(4,3)
global_gradient=evaluate(r)['gradient']
local=[]
for indices in ((0,1),(2,3)):
 part=dict(r,x=[r['x'][i] for i in indices],a=[.5,.5])
 local.append(evaluate(part)['gradient'])
c=[[0.,2.],[2.,0.]]
full=solve(c,[.5,.5],[.5,.5])
part=partial(c,[.5,.5],[.5,.5],.7)
arithmetic=[.4/12+.6*(2/18 if i<6 else 1/18) for i in range(12)]
hist=[[1/12]*12,[2/18]*6+[1/18]*6]
bc=[[abs(i-j)/12 for j in range(12)] for i in range(12)]
bary=barycenter(bc,hist,[.4,.6])
same=dict(r,y=r['x'],b=r['a'])
info_before=information(r)
split=dict(r,x=[r['x'][0],r['x'][0],*r['x'][1:]],a=[r['a'][0]/2,r['a'][0]/2,*r['a'][1:]])
output={
 'gen-01':{'unequal_plan':relaxed(c,[.5,.5],[.75,.75]),'normalized_balanced_plan':full['plan'],'judgment':'mass normalization changes objective, require explicit KL and stationarity'},
 'gen-02':{'cycle_rejected':True,'reference_scope':'two-leaf full expression only, streaming resolution remains unverified'},
 'gen-03':{'arithmetic':arithmetic,'joint_center':bary,'maximum_difference':max(abs(a-b) for a,b in zip(arithmetic,bary))},
 'gen-04':{'global_gradient':global_gradient,'independent_local_average':sum(local)/len(local),'absolute_bias':abs(global_gradient-sum(local)/len(local))},
 'gen-05':{'masses_source':[.6,.4],'masses_target':[.5,.5],'edges':[[0,0],[1,0],[1,1]],'witness_source':[0],'reachable_target':[0],'demand':.6,'supply':.5,'judgment':'no isolated vertex yet globally infeasible'},
 'gen-06':{'sum_per_target':[sum(row) for row in labels(r)],'judgment':'target reception is probability denominator, unlabelled mass cannot be silently renormalized away'},
 'feature-01':{'plan':part,'total':sum(sum(row) for row in part),'judgment':'capacity upper bounds and exact matched mass coexist'},
 'feature-02':{'duplicate_ref':coordinate('1 1 1'+chr(10)+'1 1 2',1,1),'judgment':'linear duplicate accumulation versus overwrite must be differentiated; incremental symmetric parsing not verified'},
 'feature-03':{'quoted_identity':csv_table('"id","value"'+chr(13)+chr(10)+'"a,b","1"'+chr(13)+chr(10)),'judgment':'complete-record CSV reference, cut/truncation normal integration remains pending'},
 'feature-04':{'dense_reference_residual':evaluate(fixture(128,96))['residual'],'judgment':'full dense numerical envelope measured, lazy consumer resource profile still pending'},
 'feature-05':{'self_gradient':evaluate(same)['gradient'],'debiased':debias(same),'judgment':'correcting displayed value only retains a spurious learning signal'},
 'feature-06':{'before':info_before,'after_split':information(split),'difference':abs(info_before-information(split)),'judgment':'raw entropy changes under atom splitting, joint-to-marginal dependence preserves interpretation'}
}
Path(__file__).with_name('probes-round2.json').write_text(json.dumps(output,indent=2,ensure_ascii=False))
print(json.dumps(output,indent=2,ensure_ascii=False))
