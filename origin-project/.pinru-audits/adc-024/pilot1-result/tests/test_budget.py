import unittest,json,random
from pathlib import Path
from ipc import Decoder
from ipc.budget import storage
from ipc.stream import BudgetError
from ipc.flatbuffer import FormatError
P=Path(__file__).resolve().parents[1]/"fixtures"

class BudgetTests(unittest.TestCase):
    def test_explicit_child_and_column_lifetime(self):
        raw=(P/"nested.arrows").read_bytes();d=Decoder(max_payload=650,credits=100)
        n=d.feed(raw);a=d.poll();borrow=a.columns[0]
        nested=next(c for c in a.columns if c.children)
        child=nested.children[0].hold();value=child.to_pylist()
        held=borrow.hold();d.release(a)
        self.assertEqual(child.to_pylist(),value)
        with self.assertRaises(RuntimeError):borrow.to_pylist()
        self.assertEqual(d.feed(raw[n:]),0)
        held.release();self.assertEqual(d.feed(raw[n:]),0)
        child.release();n+=d.feed(raw[n:]);self.assertEqual(n,len(raw))
        b=d.poll();d.release(b);d.finish();self.assertEqual(d.payload_bytes,0)
        self.assertLessEqual(d.peak_payload,650)
        with self.assertRaises(ValueError):child.release()
    def test_old_dictionary_leases(self):
        for name in ("replacement","delta"):
            raw=(P/(name+".arrows")).read_bytes();d=Decoder(credits=100)
            d.feed(raw);leases=[];expected=[]
            while (b:=d.poll()) is not None:
                leases.append(b.columns[0].hold());expected.append(b.columns[0].to_pylist());d.release(b)
            self.assertEqual([a.to_pylist() for a in leases],expected)
            for a in leases:a.release()
            d.finish()
    def test_cuts_random_under_cap(self):
        for name in ("nested","replacement","delta"):
            raw=(P/(name+".arrows")).read_bytes();expected=json.loads((P/(name+".json")).read_text())
            rng=random.Random(24)
            chunkings=[[1]*len(raw)]+[[i,len(raw)-i] for i in range(len(raw)+1)]
            chunkings += [[rng.randint(1,37) for _ in raw] for _ in range(20)]
            for chunks in chunkings:
                d=Decoder(max_payload=2048,credits=100);offset=0;out=[]
                for size in chunks:
                    end=min(len(raw),offset+size)
                    while offset<end:
                        n=d.feed(raw[offset:end]);self.assertGreater(n,0);offset+=n
                        while (b:=d.poll()) is not None:out.append(b.to_pydict());d.release(b)
                d.finish();self.assertEqual(out,expected);self.assertLessEqual(d.peak_payload,2048)
    def test_too_small_and_sticky(self):
        d=Decoder(max_payload=10)
        with self.assertRaises(BudgetError):d.feed((P/"nested.arrows").read_bytes())
        self.assertIsNone(d.poll())
        with self.assertRaises(FormatError):d.feed(b"")
    def test_invalid_record_is_atomic(self):
        import struct
        from ipc.flatbuffer import Table
        raw=bytearray((P/"replacement.arrows").read_bytes());pos=0
        while pos<len(raw):
            size=struct.unpack_from("<I",raw,pos)[0];pos+=4
            if size==0xffffffff:size=struct.unpack_from("<I",raw,pos)[0];pos+=4
            if not size:break
            table=Table(raw[pos:pos+size]);kind=table.scalar(1,"B");body=table.scalar(3,"q")
            if kind==3:
                record=table.table(2);p=record.vector(2,16)[1];offset=record.u(p,"q")
                struct.pack_into("<i",raw,pos+size+offset,-1);break
            pos+=size+body
        d=Decoder(credits=100)
        with self.assertRaises(FormatError):d.feed(raw)
        self.assertIsNone(d.poll())

    def test_compression_refusal(self):
        d=Decoder()
        with self.assertRaisesRegex(FormatError,"compression explicitly"):d.feed((P/"lz4.arrows").read_bytes())
        self.assertIsNone(d.poll())
if __name__=="__main__":unittest.main()
