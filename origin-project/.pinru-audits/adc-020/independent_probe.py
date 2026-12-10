import sys, json, math, random, tempfile, pathlib, hashlib
from decimal import Decimal as D, getcontext
sys.path.insert(0,'/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-020')
from survival.observations import Observation, Cohort
from survival.stream import RecordStream
from survival.timeline import Grid
from survival.objective import evaluate
from survival.training import State, train_step
from survival.prediction import predict
from survival.diagnostics import exposure_report
from survival.checkpoint import save, load
getcontext().prec=60

def main():
    rng=random.Random(20261210); ends=(1.,2.,5.,9.); g=Grid(ends)
    logs=((-2.,-3.,-4.),(-1.,-2.,-3.),(-3.,-1.,-2.),(-2.,-4.,-1.))
    s=State(logs,((0.,0.,0.),)*4)
    rows=tuple(Observation(str(i),rng.uniform(0,.9),ends[i%4] if i%5==0 else rng.uniform(1,9),i%4,rng.uniform(.1,3)) for i in range(200))
    # Reference directly integrates per-record intervals; event bin from explicit interval predicates.
    loss=D(0); grad=[[D(0) for _ in range(3)] for _ in range(4)]
    for o in rows:
        prev=D(0)
        for b,e in enumerate(ends):
            dt=max(D(0),min(D(o.exit),D(e))-max(D(o.entry),prev))
            for c in range(3):
                event=int(o.cause==c+1 and prev < D(o.exit) <= D(e))
                term=D(o.weight)*(dt*D(logs[b][c]).exp()-event*D(logs[b][c]))
                loss+=term
                grad[b][c]+=D(o.weight)*(dt*D(logs[b][c]).exp()-event)
            prev=D(e)
    actual=evaluate(g.compile(rows),logs)
    err_loss=abs(actual.loss-float(loss));err_grad=max(abs(actual.gradient[b][c]-float(grad[b][c])) for b in range(4) for c in range(3))
    assert err_loss<1e-11 and err_grad<1e-11
    # Reference conditional probabilities from a 60-digit joint competing-risk recursion.
    pred_err=0.
    for start,stop in [(0.,9.),(.5,1.),(1.,5.),(2.,7.),(8.,9.)]:
        surv=D(1);inc=[D(0)]*3;left=D(0)
        for b,e in enumerate(ends):
            dt=max(D(0),min(D(stop),D(e))-max(D(start),left)); rates=[D(v).exp() for v in logs[b]];total=sum(rates)
            mass=surv*(D(1)-(-total*dt).exp())
            inc=[x+mass*r/total for x,r in zip(inc,rates)];surv*=(-total*dt).exp();left=D(e)
        p=predict(s,g,start,stop)
        pred_err=max(pred_err,abs(float(surv)-p['survival']),*(abs(float(a)-b) for a,b in zip(inc,p['incidence'])))
        assert abs(sum(p['incidence'])+p['survival']-1)<1e-14
    assert pred_err<1e-14
    print('DECIMAL_REFERENCE',json.dumps(dict(seed=20261210,subjects=len(rows),loss_error=err_loss,max_gradient_error=err_grad,max_prediction_error=pred_err)))
    raw=b''.join((json.dumps(dict(id='x'+str(i),entry=0,exit=1,cause=i%4))+'\n').encode() for i in range(20))
    for case in range(100):
        co=Cohort(3);st=RecordStream(co);pos=0
        while pos<len(raw):
            n=rng.randint(1,17);st.feed(raw[pos:pos+n]);pos+=n
        st.finish();assert len(co.snapshot())==20
    print('STREAM_100_RANDOM_PARTITIONS PASS')
    a,ra=train_step(s,g,rows,1);b,rb=train_step(s,g,rows,3)
    print('WORKER_COMPARISON',json.dumps(dict(exact_equal=a==b,max_rate_delta=max(abs(x-y) for rr,ss in zip(a.log_rates,b.log_rates) for x,y in zip(rr,ss)),loss_delta=ra['loss']-rb['loss'])))
    with tempfile.TemporaryDirectory() as td:
        path=pathlib.Path(td)/'s.json';save(path,a,g);restored,rg=load(path)
        c,_=train_step(a,g,rows,1);d,_=train_step(restored,rg,rows,1);assert c==d
        print('RESUME_IDENTICAL PASS')
        bad=State(((-2.,),(-1.,)),((0.,),(0.,)))
        for action in [lambda:save(path,bad,Grid((1.,))),lambda:predict(bad,Grid((1.,)),0,1),lambda:train_step(bad,Grid((1.,)),rows)]:
            try: action()
            except ValueError: pass
            else: raise AssertionError('shape should reject')
        # Valid checksum with semantically invalid dimensions must also reject.
        save(path,bad,Grid((1.,2.)));env=json.loads(path.read_text());env['payload']['ends']=[1.]
        canonical=json.dumps(env['payload'],sort_keys=True,separators=(',',':'),allow_nan=False).encode()
        env['sha256']=hashlib.sha256(canonical).hexdigest();path.write_text(json.dumps(env))
        try: load(path)
        except ValueError: pass
        else: raise AssertionError('load shape should reject')
        print('SHAPE_SAVE_LOAD_PREDICT_TRAIN_REJECTION PASS')
    lr=[[-2.]];vv=[[0.]];mutable=State(lr,vv);before=mutable.fingerprint;lr[0][0]=2.;vv[0][0]=99.
    assert mutable.fingerprint==before and mutable.log_rates==((-2.,),) and mutable.velocity==((0.,),)
    ee=[1.];gg=Grid(ee);ee[0]=-1.;assert gg.ends==(1.,)
    print('STATE_GRID_OWNERSHIP PASS')
if __name__=='__main__': main()
