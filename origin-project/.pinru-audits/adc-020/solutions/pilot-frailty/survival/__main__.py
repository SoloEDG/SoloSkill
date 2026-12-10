import argparse,json,math
from dataclasses import asdict
from .observations import Cohort
from .stream import RecordStream
from .timeline import Grid
from .training import State,FrailtyState,train_step
from .frailty import GroupCohort,train_group_step,predict_group
from .prediction import predict
from .diagnostics import exposure_report
from .checkpoint import save,load

def main():
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--ends',default='1,2,4,8');p.add_argument('--causes',type=int,default=2);p.add_argument('--workers',type=int,default=1);p.add_argument('--steps',type=int,default=3);p.add_argument('--checkpoint');p.add_argument('--theta',type=float);p.add_argument('--target-group');p.add_argument('--target');p.add_argument('--cutoff',type=float);p.add_argument('--stop',type=float);a=p.parse_args()
    if a.workers < 1 or a.steps < 0 or a.causes < 1:
        p.error('workers and causes must be positive; steps must be nonnegative')
    if any(v is not None for v in (a.target_group,a.target,a.cutoff,a.stop)) and (a.theta is None or a.target_group is None or a.target is None or a.cutoff is None):
        p.error('group prediction requires --theta, --target-group, --target and --cutoff')
    cohort=Cohort(a.causes) if a.theta is None else GroupCohort(a.causes)
    stream=RecordStream(cohort)
    with open(a.input,'rb') as f:
        for block in iter(lambda:f.read(8192),b''):stream.feed(block)
    stream.finish();grid=Grid(tuple(map(float,a.ends.split(',')))); rows=cohort.snapshot()
    state=State(tuple((math.log(0.1),)*a.causes for _ in grid.ends),tuple((0.0,)*a.causes for _ in grid.ends))
    if a.theta is not None:
        state=FrailtyState(state.log_rates,state.velocity,theta=a.theta)
    history=[]
    for _ in range(a.steps):
        if a.theta is None:
            state,r=train_step(state,grid,rows,a.workers)
        else:
            state,r=train_group_step(state,grid,tuple(rows[i::a.workers] for i in range(a.workers)),a.workers)
        history.append(r)
    if a.checkpoint:
        save(a.checkpoint,state,grid);restored,g=load(a.checkpoint)
        if restored!=state or g!=grid:raise RuntimeError('checkpoint mismatch')
    if a.theta is None:
        output=dict(history=history,prediction=predict(state,grid,0,grid.ends[-1]),diagnostics=exposure_report(grid,rows,a.causes))
    else:
        output=dict(history=history,theta=state.theta,model=state.fingerprint)
        if a.target is not None:
            members=tuple(o for o in rows if o.group==a.target_group)
            prediction=predict_group(state,grid,members,a.target,a.cutoff,grid.ends[-1] if a.stop is None else a.stop)
            prediction['evidence']=asdict(prediction['evidence'])
            output['prediction']=prediction
    print(json.dumps(output,allow_nan=False))
if __name__=='__main__':main()
