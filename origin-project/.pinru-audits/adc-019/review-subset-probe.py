import sys
from pathlib import Path
import json,math,time,statistics,itertools,hashlib
audit=Path(__file__).resolve().parent
sys.path.insert(0,str(audit.parents[1]/'adc-019'))
from gaussian import posterior,fit

def rows(seed,count=64):
    import random
    rng=random.Random(seed)
    return [dict(id=str(i),x=[rng.random() for _ in range(3)],y=rng.random(),precision=.5+rng.random()) for i in range(count)]
obs=rows(19)
prior=posterior([[1.,0,0],[0,1.,0],[0,0,1.]],[0.,0.,0.])
groups=[obs[:48],obs[16:]]
local=[fit(group,prior) for group in groups]
def merge():
    seen={}
    for group in groups:
        for row in group:
            if row['id'] in seen and seen[row['id']]!=row:raise ValueError('conflict')
            seen[row['id']]=row
    return fit(list(seen.values()),prior)
clocks=[]
for _ in range(3):
    t=time.perf_counter_ns();out=merge();clocks.append(time.perf_counter_ns()-t)
actual=fit(obs,prior)
error=max(abs(a-b) for a,b in zip(out['mean'],actual['mean']))
naive=posterior([[sum(m['precision'][i][j] for m in local)-prior['precision'][i][j] for j in range(3)] for i in range(3)],[sum(m['natural'][i] for m in local)-prior['natural'][i] for i in range(3)])
# Joint Gaussian noisy-query information from the precision log determinant.
queries=[dict(id='q'+str(i),x=[math.sin(i+1),math.cos(i+1),1.],y=0.,precision=1.) for i in range(8)]
def select():
    best=None
    for indices in itertools.combinations(range(len(queries)),2):
        model=fit([queries[i] for i in indices],actual)
        gain=(model['logdet_precision']-actual['logdet_precision'])/2
        if best is None or gain>best[0]:best=(gain,indices)
    return best
times=[]
for _ in range(3):
    t=time.perf_counter_ns();choice=select();times.append(time.perf_counter_ns()-t)
output={'baselineSha256':json.loads((audit/'manifest.json').read_text())['snapshotSha256'],
        'gen-04':{'scope':'central overlap-row dedup and one posterior; no IPC or posterior-only unknown overlap inference',
                  'clock_ns':clocks,'median_ns':statistics.median(clocks),'mean_error':error,
                  'naive_common_prior_subtraction_mean_error':max(abs(a-b) for a,b in zip(naive['mean'],actual['mean']))},
        'gen-06':{'scope':'8 candidates choose2 exhaustive batch gain, same known Gaussian precision; no unknown-noise integration',
                  'clock_ns':times,'median_ns':statistics.median(times),'selection':choice,
                  'repeat_query_naive_gain':math.log(2),'repeat_query_joint_gain':.5*math.log(3)}}
(audit/'review-subset-probe.json').write_text(json.dumps(output,indent=2))
print(json.dumps(output,indent=2))
