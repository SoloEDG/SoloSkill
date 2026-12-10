# coding: utf-8
"""Research oracles outside the submitted baseline. No solver receives this file."""
import csv
import io
import json
import math
from pathlib import Path
import random
import statistics
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'adc-018'))
from masslab import distances,evaluate,fixture,solve,step

def lse(values):
    peak=max(values)
    if peak==-math.inf:return peak
    return peak+math.log(math.fsum(math.exp(v-peak) for v in values))

def relaxed(c,a,b,eps=.3,rho=1.,limit=300):
    n,m=len(a),len(b)
    f=[0.]*n;g=[0.]*m
    factor=rho/(rho+eps)
    for _ in range(limit):
        f=[factor*eps*(math.log(a[i])-lse([(g[j]-c[i][j])/eps for j in range(m)])) for i in range(n)]
        g=[factor*eps*(math.log(b[j])-lse([(f[i]-c[i][j])/eps for i in range(n)])) for j in range(m)]
    return [[math.exp((f[i]+g[j]-c[i][j])/eps) for j in range(m)] for i in range(n)]

def barycenter(cost,hist,weights,eps=.3,limit=100):
    size=len(cost)
    kernels=[[math.exp(-c/eps) for c in row] for row in cost]
    v=[[1.]*size for _ in hist]
    q=[1/size]*size
    for _ in range(limit):
        u=[];kv=[]
        for b,vec in zip(hist,v):
            z=[math.fsum(kernels[i][j]*vec[j] for j in range(size)) for i in range(size)]
            u.append([b[i]/z[i] for i in range(size)])
        for values in u:
            kv.append([math.fsum(kernels[i][j]*values[i] for i in range(size)) for j in range(size)])
        q=[math.exp(math.fsum(w*math.log(z[j]) for w,z in zip(weights,kv))) for j in range(size)]
        v=[[q[j]/z[j] for j in range(size)] for z in kv]
    return q

def sparse(c,a,b,allowed,eps=.3,limit=300):
    n,m=len(a),len(b);f=[0.]*n;g=[0.]*m
    for _ in range(limit):
        f=[eps*(math.log(a[i])-lse([(g[j]-c[i][j])/eps for j in range(m) if (i,j) in allowed])) for i in range(n)]
        g=[eps*(math.log(b[j])-lse([(f[i]-c[i][j])/eps for i in range(n) if (i,j) in allowed])) for j in range(m)]
    return [[math.exp((f[i]+g[j]-c[i][j])/eps) if (i,j) in allowed else 0. for j in range(m)] for i in range(n)]

def partial(c,a,b,mass,eps=.3,limit=300):
    n,m=len(a),len(b)
    p=[[math.exp(-v/eps) for v in row] for row in c]
    corrections=[[[1.]*m for _ in range(n)] for _ in range(3)]
    for _ in range(limit):
        for phase in range(3):
            z=[[p[i][j]*corrections[phase][i][j] for j in range(m)] for i in range(n)]
            if phase==0:
                factors=[min(1.,a[i]/math.fsum(z[i])) for i in range(n)]
                new=[[z[i][j]*factors[i] for j in range(m)] for i in range(n)]
            elif phase==1:
                factors=[min(1.,b[j]/math.fsum(z[i][j] for i in range(n))) for j in range(m)]
                new=[[z[i][j]*factors[j] for j in range(m)] for i in range(n)]
            else:
                factor=mass/math.fsum(sum(z,[]))
                new=[[v*factor for v in row] for row in z]
            corrections[phase]=[[z[i][j]/new[i][j] for j in range(m)] for i in range(n)]
            p=new
    return p

def labels(row):
    result=evaluate(row)
    classes=[i%3 for i in range(len(row['x']))]
    predicted=[[math.fsum(result['plan'][i][j] for i in range(len(classes)) if classes[i]==k)/row['b'][j]
                for k in range(3)] for j in range(len(row['y']))]
    return predicted

def information(row):
    p=evaluate(row)['plan'];a=row['a'];b=row['b'];total=math.fsum(a)
    return math.fsum(v/total*math.log(v*total/(a[i]*b[j]))
                    for i,r in enumerate(p) for j,v in enumerate(r) if v)

def debias(row):
    xx=dict(row,y=row['x'],b=row['a'])
    yy=dict(row,x=row['y'],a=row['b'])
    xy=evaluate(row);x=evaluate(xx);y=evaluate(yy)
    return {'value':xy['value']-(x['value']+y['value'])/2,
            'gradient':xy['gradient']-(x['gradient']+y['gradient'])/2}

def hierarchical(node,library,path=()):
    if isinstance(node,str):
        if node in path:raise ValueError('cycle')
        return hierarchical(library[node],library,path+(node,))
    if 'point' in node:return [(node['point'],node['mass'])]
    values=[]
    for child,weight in node['children']:
        items=hierarchical(child,library,path)
        total=math.fsum(v for _,v in items)
        values.extend((point,mass*weight/total) for point,mass in items)
    return values

def coordinate(text,n,m):
    cost=[[0.]*m for _ in range(n)]
    for line in text.splitlines():
        if not line or line.startswith('%'):continue
        i,j,v=line.split()
        cost[int(i)-1][int(j)-1]+=float(v)
    return cost

def csv_table(text):
    rows=list(csv.reader(io.StringIO(text,newline=''),strict=True))
    identities=[row[0] for row in rows[1:]]
    if len(set(identities))!=len(identities):raise ValueError('duplicate')
    return identities,[[float(v) for v in row[1:]] for row in rows[1:]]

def timed(fn):
    times=[]
    value=None
    for _ in range(3):
        before=time.perf_counter_ns();value=fn();times.append(time.perf_counter_ns()-before)
    return {'times_ns':times,'median_ns':statistics.median(times),'result':value}

def main():
    rng=random.Random(18)
    row=fixture(24,20);c=distances(row)
    hist=[[1/12]*12,[2/18]*6+[1/18]*6]
    bc=[[abs(i-j)/12 for j in range(12)] for i in range(12)]
    library={'a':{'point':[0.,1.],'mass':.3},'b':{'point':[1.,0.],'mass':.7}}
    expression={'children':[['a',.3],['b',.7]]}
    mm=''.join('%d %d %.17g\n'%(i+1,j+1,c[i][j]) for i in range(24) for j in range(20))
    csvtext='id,value\r\n'+''.join('"%s",%s\r\n'%(str(i),rng.random()) for i in range(1000))
    merged=fixture(32,24)
    model={'theta':0.,'velocity':0.,'iteration':0}
    calls={
      'gen-01':lambda:relaxed(c,row['a'],[v*1.5 for v in row['b']]),
      'gen-02':lambda:hierarchical(expression,library),
      'gen-03':lambda:barycenter(bc,hist,[.4,.6]),
      'gen-04':lambda:step(model,[merged]),
      'gen-05':lambda:sparse(c,row['a'],row['b'],{(i,j) for i in range(24) for j in range(20)}),
      'gen-06':lambda:labels(row),
      'feature-01':lambda:partial(c,row['a'],row['b'],.7),
      'feature-02':lambda:solve(coordinate(mm,24,20),row['a'],row['b']),
      'feature-03':lambda:csv_table(csvtext),
      'feature-04':lambda:evaluate(fixture(128,96)),
      'feature-05':lambda:debias(row),
      'feature-06':lambda:information(row),
    }
    output={}
    for key,fn in calls.items():
        measured=timed(fn)
        raw=measured.pop('result')
        measured['result_digest']=__import__('hashlib').sha256(json.dumps(raw,sort_keys=True).encode()).hexdigest()
        # Slow references set a feasibility envelope; this is not a P6 solve.
        measured['budget_ns']=int(measured['median_ns']*2)
        output[key]=measured
    Path(__file__).with_name('reference-measurements.json').write_text(json.dumps(output,indent=2))
    print(json.dumps(output,indent=2))
if __name__=='__main__':main()
