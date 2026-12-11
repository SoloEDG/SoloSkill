import time

class Session:
    """Parent-owned step/phase envelope and common deadline across peers."""
    def __init__(self,connections,step,timeout=15.):
        self.connections=connections;self.step=step;self.deadline=time.monotonic()+timeout;self.bytes_sent=0
    def send(self,rank,phase,payload):
        import pickle
        msg=(self.step,phase,payload)
        self.bytes_sent+=len(pickle.dumps(msg,protocol=5))
        self.connections[rank].send(msg)
    def receive_one(self,rank,phase):
        conn=self.connections[rank]
        if not conn.poll(max(0,self.deadline-time.monotonic())):raise RuntimeError('worker deadline rank %d'%rank)
        try:step,kind,payload=conn.recv()
        except (EOFError,OSError) as e:raise RuntimeError('worker disconnected rank %d'%rank) from e
        if step!=self.step or kind!=phase:raise RuntimeError('phase/step mismatch')
        return payload
    def receive(self,phase):
        return [self.receive_one(rank,phase) for rank in range(len(self.connections))]

def worker_receive(conn,step,phase):
    msg=conn.recv()
    if msg is None:raise EOFError('session closed')
    got,kind,value=msg
    if got!=step or kind!=phase:raise RuntimeError('worker phase mismatch')
    return value
