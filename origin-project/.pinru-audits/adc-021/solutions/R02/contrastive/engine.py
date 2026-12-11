import multiprocessing as mp
import os,time,tracemalloc
import numpy as np
from .pairs import Registry
from .schedule import shard,balanced
from .towers import encode,pullback
from .objective import anchor_loss
from .state import commit
from . import bounded
from .transport import Session,worker_receive

# Each worker encodes and recomputes backward only for its assigned occurrences.
# Only projected features and their derivatives cross the post-encoding boundary.
def _worker(conn):
    try:
        while True:
            msg=conn.recv()
            if msg is None:return
            step,phase,payload=msg
            if phase!='start':raise RuntimeError('expected start')
            pairs,params,scale,crash,rows=payload
            if crash=='start':os._exit(23)
            tracemalloc.start()
            dl=params['left_w1'].shape[0];dr=params['right_w1'].shape[0]
            left=np.asarray([p.left for p in pairs],dtype=float).reshape(-1,dl)
            right=np.asarray([p.right for p in pairs],dtype=float).reshape(-1,dr)
            a=bounded.features(left,params,'left',rows);b=bounded.features(right,params,'right',rows)
            conn.send((step,'features',(a,b,os.getpid())))
            aa,bb,ix=worker_receive(conn,step,'global')
            result=bounded.owned_objective(aa,bb,ix,scale,rows)
            loss,ga,gb,gs=result
            conn.send((step,'contribution',(loss,gs)))
            del result,aa,bb,a,b,ix
            bias=worker_receive(conn,step,'bias_carry')
            pg=bounded.backward(left,ga,params,'left',rows,bias['left_b1']);pg.update(bounded.backward(right,gb,params,'right',rows,bias['right_b1']))
            if crash=='after_backward':os._exit(23)
            conn.send((step,'parameter_gradient',(pg,bias)))
            peak=tracemalloc.get_traced_memory()[1];tracemalloc.stop()
            conn.send((step,'peak',peak))
            del pairs,params,left,right,ga,gb,pg,bias,payload,msg
    except (EOFError,BrokenPipeError):pass
    finally:conn.close()

class Trainer:
    def __init__(self,world=2,timeout=15.,block_rows=16):
        if not isinstance(world,int) or world<1:raise ValueError('positive world required')
        if not isinstance(block_rows,int) or isinstance(block_rows,bool) or block_rows<1:raise ValueError('positive block_rows required')
        self.block_rows=block_rows
        self.world=world;self.timeout=timeout;self._counter=0;self._workers=[];self._connections=[]
    def _start(self):
        context=mp.get_context('spawn')
        for _ in range(self.world):
            parent,child=context.Pipe();p=context.Process(target=_worker,args=(child,),daemon=True)
            p.start();child.close();self._workers.append(p);self._connections.append(parent)
    def close(self):
        for c in self._connections:
            try:c.send(None)
            except (OSError,EOFError):pass
            c.close()
        for p in self._workers:
            p.join(timeout=.5)
            if p.is_alive():p.terminate();p.join(timeout=2)
            if p.is_alive():p.kill();p.join()
        self._workers=[];self._connections=[]
    def __enter__(self):self._start();return self
    def __exit__(self,*args):self.close()
    def step(self,state,pairs,counts=None,crash_rank=None,crash_phase='start'):
        if crash_phase not in ('start','after_backward'):raise ValueError('invalid crash phase')
        if crash_rank is not None and (not isinstance(crash_rank,int) or not 0<=crash_rank<self.world):raise ValueError('invalid crash rank')
        registry=Registry()
        for p in pairs:registry.add(p)
        if len(registry)!=len(pairs):raise ValueError('deduplicate retransmission before scheduling')
        counts=balanced(len(pairs),self.world) if counts is None else counts
        if len(counts)!=self.world:raise ValueError('one count per worker')
        pieces=shard(pairs,counts)
        if not pairs:return state,{'loss':0.,'worker_pids':[],'skipped':True}
        if not self._workers:self._start()
        self._counter+=1;session=Session(self._connections,self._counter,self.timeout);start=time.perf_counter()
        try:
            for rank,part in enumerate(pieces):session.send(rank,'start',(part,state.params,state.log_scale,crash_phase if rank==crash_rank else None,self.block_rows))
            features=session.receive('features');a=np.concatenate([x[0] for x in features]);b=np.concatenate([x[1] for x in features]);ix=[];offset=0
            for rank,n in enumerate(counts):
                local=np.arange(offset,offset+n);ix.append(local);offset+=n
                session.send(rank,'global',(a,b,local))
            pids=[x[2] for x in features]
            del features,a,b
            contributions=session.receive('contribution')
            loss=sum(x[0] for x in contributions)
            scale_gradient=sum(x[1] for x in contributions)
            del contributions
            gradients={k:np.zeros_like(v) for k,v in state.params.items()}
            bias={k:np.zeros_like(v) for k,v in state.params.items() if k.endswith('_b1')}
            peaks=[]
            for rank in range(self.world):
                session.send(rank,'bias_carry',bias)
                piece,bias=session.receive_one(rank,'parameter_gradient')
                for k,g in piece.items():gradients[k]+=g
                peaks.append(session.receive_one(rank,'peak'))
                del piece,g
            gradients.update(bias)
            updated=commit(state,gradients,scale_gradient)
            return updated,{'loss':loss,'gradients':gradients,'scale_gradient':scale_gradient,'worker_pids':pids,'worker_traced_peak_bytes':peaks,'wire_bytes_sent':session.bytes_sent,'seconds':time.perf_counter()-start,'counts':list(counts)}
        except BaseException:
            self.close()
            raise

def reference(state,pairs):
    if not pairs:return state,{'loss':0.}
    a,ca=encode(np.asarray([p.left for p in pairs]),state.params,'left')
    b,cb=encode(np.asarray([p.right for p in pairs]),state.params,'right')
    loss,ga,gb,gs=anchor_loss(a,b,np.arange(len(pairs)),state.log_scale)
    pg=pullback(ga,ca,state.params,'left');pg.update(pullback(gb,cb,state.params,'right'))
    return commit(state,pg,gs),{'loss':loss,'gradients':pg,'scale_gradient':gs}
