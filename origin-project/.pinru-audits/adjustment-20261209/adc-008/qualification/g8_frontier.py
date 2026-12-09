import json
import statistics
from pathlib import Path

root=Path(__file__).parent
runs=json.loads((root/'g8-cost-round2.json').read_text())['runs']
sizes=(1,2,4,8,16,32)
cost={n:statistics.median(next(x['wallMedianMs'] for x in run if x['rows']==n) for run in runs) for n in sizes}

def service(n):
    return cost[min((v for v in sizes if v>=n),default=32)]

def simulate(arrivals,batch,wait,deadline):
    clock=0.;head=0;lat=[]; batches=[]
    while head<len(arrivals):
        if clock<arrivals[head]:clock=arrivals[head]
        last=min(head+batch-1,len(arrivals)-1)
        threshold=arrivals[last]
        ready=min(threshold,arrivals[head]+wait)
        if ready>clock:clock=ready
        end=head
        while end<len(arrivals) and end<head+batch and arrivals[end]<=clock+1e-12:end+=1
        if end==head:raise AssertionError('empty batch')
        clock+=service(end-head)
        lat.extend(clock-arrivals[j] for j in range(head,end))
        batches.append(end-head)
        head=end
    return {'maxMs':max(lat),'p95Ms':sorted(lat)[int(.95*(len(lat)-1))],
            'misses':sum(x>deadline+1e-12 for x in lat),'batches':len(batches),'maxBatchUsed':max(batches),
            'completed':len(lat)}

traces={'burst':{'arrivals':[i*.025 for i in range(128)],'deadline':1.0},
        'sparse':{'arrivals':[i*1.0 for i in range(20)],'deadline':.5},
        'mixed':{'arrivals':sorted([cycle*4+i*.025 for cycle in range(4) for i in range(32)]+[i*.9+.7 for i in range(15)]),'deadline':.7}}
policies=[]
for n in sizes:
 for wait in (0,.05,.1,.15,.2,.25,.3,.5):
  result={name:simulate(t['arrivals'],n,wait,t['deadline']) for name,t in traces.items()}
  policies.append({'maxBatch':n,'maxWaitMs':wait,'traces':result,'totalMisses':sum(x['misses'] for x in result.values())})
policies.sort(key=lambda p:(p['totalMisses'],sum(x['p95Ms'] for x in p['traces'].values())))
out={'costMedianOfMediansMs':cost,'traceSpec':{k:{'count':len(v['arrivals']),'deadlineMs':v['deadline'],'arrivalsMs':v['arrivals']} for k,v in traces.items()},
     'model':'discrete event simulation using measured GPU host wall median; optimistic constant service cost; no live arrival or concurrency jitter','topPolicies':policies[:12],'allPolicies':policies}
(root/'g8-frontier-round2.json').write_text(json.dumps(out,indent=2)+'\n')
print('cost',cost)
for p in policies[:8]:print(p['maxBatch'],p['maxWaitMs'],p['totalMisses'],{n:(v['p95Ms'],v['misses']) for n,v in p['traces'].items()})
