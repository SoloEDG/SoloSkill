# coding: utf-8
from pathlib import Path
import json,sys,hashlib
A=Path(__file__).parent;P=A.parent.parent.parent/'adc-020';sys.path.insert(0,str(P))
from survival.observations import Cohort,Observation
from survival.stream import RecordStream
from survival.timeline import Grid
from survival.training import State,train_step
from survival.prediction import predict
base=dict(id='person-a',entry=1.,exit=4.,cause=1)
requirements=[('disease_history',[(1.,'entry'),(2.,'relapse'),(3.,'relapse'),(4.,'terminal')]),('visits',[(2.,[0,1]),(3.,[1,2])]),('susceptibility_features',[1.,.5]),('measurements',[(1.5,2.),(2.5,4.)]),('dropout_type','health-dependent'),('risk_features',[1.,2.]),('onset_range',[0.,.5]),('clock_bounds',[-.1,.1]),('decision_policy',{'decision_times':[2.,3.]}),('population_constraints',[{'group':'g','window':4.,'bounds':[.2,.3]}]),('loss_tolerance',.01),('feature_owners',{'site-a':[1.,2.],'site-b':[3.,4.]})]
result=[]
for i,(key,value) in enumerate(requirements):
 c=Cohort(2);s=RecordStream(c);request=dict(base);request[key]=value
 try:s.feed((json.dumps(request)+'\n').encode());s.finish();observation='accepted'
 except Exception as e:observation=type(e).__name__+': '+str(e)
 assert not c.snapshot()
 standard=Cohort(2);standard.publish([base]);grid=Grid((2.,4.,8.));state=State(((-2.,-3.),)*3,((0.,0.),)*3)
 out,report=train_step(state,grid,standard.snapshot());prediction=predict(out,grid,1.,4.)
 result.append(dict(id='feature-%02d'%(i+1),requiredInput=request,ingressActual=observation,cohortAfterFailure=len(c.snapshot()),nearestSupportedInput=base,nearestTrainingReport=report,nearestPrediction=prediction,support='specialized core ability not expressed by baseline; standard workflow works',limitation='Ingress rejection is contract evidence, not proof that every custom external composition is impossible. No solver or budget pass inferred.'))
print(json.dumps(result,ensure_ascii=False,indent=2))
