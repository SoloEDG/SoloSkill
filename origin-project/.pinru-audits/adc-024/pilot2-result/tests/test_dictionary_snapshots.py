import unittest,weakref,gc
from ipc import Decoder
from ipc.flatbuffer import FormatError
from ipc.dictionary import Dictionaries
from stress_support import workload,schema,dict_message,batch_message

def consume(raw,oracle,chunk):
    d=Decoder(credits=40);held=[];index=0;offset=0
    while offset<len(raw):
        end=min(len(raw),offset+chunk);n=d.feed(memoryview(raw)[offset:end]);offset+=n
        while (b:=d.poll()) is not None:
            assert b.to_pydict()==oracle[index],index
            # Mutating exported nested results cannot modify later reads.
            out=b.to_pydict();out["history"][0][0]["label"]="changed"
            assert b.to_pydict()==oracle[index]
            if (index+1)%64==0:held.append((b,index))
            else:d.release(b)
            index+=1
        assert n or offset==len(raw)
    d.finish();assert index==len(oracle)
    for b,i in held:assert b.to_pydict()==oracle[i]
    for b,i in held:d.release(b)
    return d

class SnapshotTests(unittest.TestCase):
    def test_stress_chunks(self):
        raw,oracle=workload()
        for chunk in (len(raw),997,1):consume(raw,oracle,chunk)
    def test_reclaim_and_invalid(self):
        d=Decoder(credits=4);d.feed(schema()+dict_message(["old"])+batch_message(1));old=d.poll()
        snapshot=weakref.ref(old.columns[0].dictionary)
        d.feed(dict_message(["more"],True)+batch_message(2));new=d.poll()
        self.assertEqual(old.to_pydict()["label"],["old","old","old",None])
        with self.assertRaises(FormatError):d.feed(dict_message(["bad"],True,invalid=True))
        self.assertEqual(new.to_pydict()["label"],["old","more","more",None])
        d.release(old);gc.collect();self.assertIsNone(snapshot())
        self.assertEqual(new.to_pydict()["label"][1],"more")
        d.release(new)
    def test_nested_dictionary_values_are_private(self):
        class Values:
            def __init__(self,values):self.values=values
            def __len__(self):return len(self.values)
            def value(self,i):return self.values[i]
        d=Dictionaries();source=[{"x":["same",None]}, {"x":["same",None]}]
        d.install(7,Values(source),False);old=d.current[7]
        source[0]["x"][0]="source changed"
        result=old.value(0);result["x"][0]="consumer changed"
        self.assertEqual(old.value(0),{"x":["same",None]})
        d.install(7,Values([{"x":["same",None]}]),True)
        self.assertEqual(len(old),2);self.assertEqual(len(d.current[7]),3)
        self.assertEqual(d.current[7].value(2),old.value(0))
    def test_delta_without_base(self):
        d=Decoder()
        with self.assertRaises(FormatError):d.feed(schema()+dict_message(["bad"],True))
if __name__=="__main__":unittest.main()
