import random
import unittest
import xml.etree.ElementTree as ET
from xmlstream import Engine
from benchmarks.predicates import chunks,selected,QUERIES,BINDINGS


def logical(node):
    return node.tag,dict(node.attrib),node.text or '',tuple((logical(c),c.tail or '') for c in node)


def records(results):
    return [(r.node_id,r.query,r.expanded_name,logical(ET.fromstring(r.xml)),r.confirmation) for r in results]


def reference(data,select):
    root=ET.fromstring(data)
    out=[]
    for node_id,q,node in select(root):
        uri,local=(node.tag[1:].split('}',1) if node.tag.startswith('{') else ('',node.tag))
        out.append((node_id,q,(uri,local),logical(node),'subtree_closed'))
    return out


class Predicates(unittest.TestCase):
    def check_chunks(self,data,queries,bindings,expected,blocks):
        engine=Engine(queries,bindings);actual=[]
        for block in blocks:
            actual.extend(engine.feed(block))
            self.assertFalse(engine.document_valid)
        actual.extend(engine.finish())
        self.assertTrue(engine.document_valid)
        self.assertEqual(records(actual),expected)
        self.assertFalse(engine.results.pending)
        self.assertFalse(engine.results.closed)
        self.assertFalse(engine.predicates.candidates)
        self.assertFalse(engine.predicates.comparisons)
        self.assertEqual(engine.retention.bytes_live,0)
        return actual

    def test_every_cut_and_byte_encodings(self):
        source='''<r xmlns:p="urn:n"><x a="1"><p:v>wrong</p:v><leaf/>
<p:v>A&amp;<![CDATA[甲]]><b>😀</b><!--ignore--><?pi ignore?>Z</p:v><p:v>A&amp;甲😀Z</p:v></x>
<x xmlns:p="other"><p:v>A&amp;甲😀Z</p:v><leaf/></x><x><z><p:v>A&amp;甲😀Z</p:v></z><leaf/></x>
<x><p:v/><leaf/></x></r>'''
        queries={'ancestor':"/r[x='wrongA&甲😀ZA&甲😀Z']",'yes':"//x[p:v='A&甲😀Z']",'empty':"//x[p:v='']",'all':'//x[@a="1"]','leaf':'//leaf'}
        def select(root):
            for i,node in enumerate(root.iter(),1):
                if node is root and any(c.tag=='x' and ''.join(c.itertext())=='wrongA&甲😀ZA&甲😀Z' for c in node):yield i,'ancestor',node
                if node.tag=='x':
                    for q,value in [('yes','A&甲😀Z'),('empty','')]:
                        if any(c.tag=='{urn:n}v' and ''.join(c.itertext())==value for c in node):yield i,q,node
                    if node.get('a')=='1':yield i,'all',node
                if node.tag=='leaf':yield i,'leaf',node
        for encoding in ('utf-8','utf-16','utf-16-le','utf-16-be'):
            text='<?xml version="1.0" encoding="%s"?>'%('UTF-8' if encoding=='utf-8' else 'UTF-16')+source
            data=text.encode(encoding);expected=reference(data,select)
            for cut in range(len(data)+1):
                self.check_chunks(data,queries,{'p':'urn:n'},expected,[data[:cut],b'',data[cut:]])
            self.check_chunks(data,queries,{'p':'urn:n'},expected,[bytes([x]) for x in data])

    def test_ancestor_barrier_and_rejection(self):
        for value in ('yes','no'):
            e=Engine({'root':"/r[gate='yes']",'child':'//leaf'})
            self.assertEqual(e.feed(b'<r><leaf>independent</leaf>'),[])
            self.assertEqual(e.feed(b'<gate>'+value.encode()+b'</gate>'),[])
            results=e.feed(b'</r>')
            self.assertEqual([r.query for r in results],(['root','child'] if value=='yes' else ['child']))
            self.assertTrue(all(r.confirmation=='subtree_closed' for r in results))
            self.assertFalse(e.document_valid);e.finish();self.assertTrue(e.document_valid)

    def test_nested_candidates_and_tail(self):
        e=Engine({'q':"//x[v='abc']",'p':"//x[v='abc']"})
        out=e.feed(b'<r><x><v>a<x><v>abc</v></x>bc</v></x><x><v>a<b/>bc</v>ignored tail<v>abc</v></x></r>')+e.finish()
        self.assertEqual([(r.node_id,r.query) for r in out],[(4,'q'),(4,'p'),(6,'q'),(6,'p')])

    def test_fixed_workload_oracle_and_random_cuts(self):
        data=b''.join(chunks());expected=reference(data,selected)
        rng=random.Random(781);blocks=[];pos=0
        while pos<len(data):
            size=rng.randint(1,8192);blocks.append(data[pos:pos+size]);pos+=size
        self.check_chunks(data,QUERIES,BINDINGS,expected,blocks)
        self.check_chunks(data,QUERIES,BINDINGS,expected,[data])

    def test_paths_and_default_namespace(self):
        data=b'<r><g id="a"><x><v>yes</v></x><z><x><v>yes</v></x></z></g><g id="b"><x><v>yes</v></x></g><x xmlns="urn:n"><v>yes</v><v xmlns="">yes</v></x></r>'
        queries={'child':"/r/g[@id='a']/x[v='yes']",
                 'deep':"//g[@id='a']//x[v='yes']",
                 'default':"//n:x[v='yes']",'qualified':"//n:x[n:v='yes']"}
        e=Engine(queries,{'n':'urn:n'})
        out=e.feed(data)+e.finish()
        self.assertEqual([(r.node_id,r.query) for r in out],
                         [(3,'child'),(3,'deep'),(6,'deep'),(11,'default'),(11,'qualified')])

    def test_strict_subset(self):
        for source in ('//x[v="a"]/y','//x[v="a"]//y','//x[v="a"][@a="b"]',
                       '//x[@a="b"][v="a"]','//x[*="a"]','//x[v/w="a"]',
                       '//x[.="a"]','//x[text()="a"]','//x[v!="a"]','//x[v="a" or v="b"]',
                       '//x[p:v="a"]','//x[v="a\'b"]','//x[v = "a"]','//x[v="a"]|//y'):
            with self.subTest(source=source),self.assertRaises(ValueError):Engine({'q':source})
        e=Engine({'q':"/r/*[v='']"});self.assertEqual(len(e.feed(b'<r><x><v/></x></r>')+e.finish()),1)

    def test_failure_after_match_and_cleanup(self):
        for suffix in (b'',b'</bad>',b'<bad></wrong>',b'</r><extra/>',b'\xff'):
            e=Engine({'parent':"/r[gate='yes']",'q':"//x[v='yes']",'child':'//leaf'})
            self.assertEqual(e.feed(b'<r><x><v>yes</v><leaf/></x><gate>yes</gate>'),[])
            with self.assertRaises(ValueError):
                e.feed(suffix);e.finish()
            self.assertFalse(e.document_valid)
            self.assertFalse(e.results.pending);self.assertFalse(e.results.closed)
            self.assertFalse(e.retention.active);self.assertEqual(e.retention.bytes_live,0)
            self.assertFalse(e.predicates.candidates);self.assertFalse(e.predicates.comparisons)
            self.assertFalse(e.structure.stack)
            with self.assertRaises(ValueError):e.feed(b'</r>')
            with self.assertRaises(ValueError):e.finish()
        e=Engine({'q':"//x[v='yes']"})
        delivered=e.feed(b'<r><x><v>yes</v></x>')
        self.assertEqual(len(delivered),1)
        with self.assertRaises(ValueError):e.feed(b'</wrong>')
        self.assertEqual(delivered[0].confirmation,'subtree_closed');self.assertFalse(e.document_valid)

    def test_parsed_whitespace_and_entities(self):
        data=b'<r><x a="&#13;&#10;&#9;"><v>A&#13;&#10;&#9;&lt;&gt;&quot;&apos;</v></x></r>'
        literal="A\r\n\t<>\"'"
        # Literal quotes remain outside the documented query grammar; test
        # parsed CR/LF/tab equality separately and serialized entities together.
        e=Engine({'q':"//x[v='A\r\n\t<>']",'all':'//x'})
        results=[]
        for byte in data:results.extend(e.feed(bytes([byte])))
        results.extend(e.finish())
        self.assertEqual([r.query for r in results],['all'])
        self.assertEqual(logical(ET.fromstring(results[0].xml)),logical(ET.fromstring(data)[0]))
        self.assertEqual(''.join(ET.fromstring(results[0].xml)[0].itertext()),literal)
        e=Engine({'q':"//x[v='A\r\n\t<>']"})
        self.assertEqual(len(e.feed(data.replace(b'&quot;&apos;',b''))+e.finish()),1)

    def test_invalid_input_at_every_cut(self):
        for source in ('<r><x><v>yes</v></x>', '<r><x><v>yes</v></x></bad>',
                       '<r><x><v>yes</v></x><z></bad></r>'):
            for encoding in ('utf-8','utf-16'):
                data=source.encode(encoding)
                for cut in range(len(data)+1):
                    e=Engine({'q':"//x[v='yes']"});delivered=[]
                    with self.assertRaises(ValueError):
                        delivered.extend(e.feed(data[:cut]))
                        delivered.extend(e.feed(data[cut:]))
                        e.finish()
                    self.assertFalse(e.document_valid)
                    self.assertTrue(all(r.confirmation=='subtree_closed' for r in delivered))
                    self.assertFalse(e.results.pending)
                    with self.assertRaises(ValueError):e.feed(b'')

    def test_no_delivery_history(self):
        import gc,weakref
        e=Engine({'q':"//x[v='yes']"});e.feed(b'<r>')
        for _ in range(100):
            out=e.feed(b'<x><v>yes</v></x>')
            ref=weakref.ref(out[0]);del out;gc.collect()
            self.assertIsNone(ref())
            self.assertFalse(e.results.pending);self.assertFalse(e.results.closed)
            self.assertFalse(e.retention.active);self.assertFalse(e.predicates.candidates)
        e.feed(b'</r>');e.finish()

    def test_namespace_failures_after_match(self):
        for invalid in (b'<p:x/>',b'<z xmlns:p="u" xmlns:q="u" p:a="1" q:a="2"/>',b'<z xmlns:xml="bad"/>'):
            e=Engine({'q':"/r[v='yes']"});e.feed(b'<r><v>yes</v>')
            with self.assertRaises(ValueError):e.feed(invalid)
            self.assertFalse(e.document_valid)
            with self.assertRaises(ValueError):e.finish()

if __name__=='__main__':unittest.main()
