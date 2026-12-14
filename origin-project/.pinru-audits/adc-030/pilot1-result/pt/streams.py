"""Purpose/slot random sources, owned by an engine, not by moving replicas."""
import hashlib,random
class Streams:
    def __init__(self,seed):self.seed=seed;self.sources={}
    def get(self,slot,purpose):
        key=(slot,purpose)
        if key not in self.sources:
            digest=hashlib.blake2b(repr((self.seed,key)).encode(),digest_size=16).digest()
            self.sources[key]=random.Random(int.from_bytes(digest,'big'))
        return self.sources[key]
    def snapshot(self):return {k:r.getstate() for k,r in self.sources.items()}
