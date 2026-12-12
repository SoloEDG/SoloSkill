import gc
import hashlib
import unittest
import xml.etree.ElementTree as ET
from xmlstream import Engine
from xmlstream.retention import BLOCK_SIZE


class Handles(unittest.TestCase):
    def parse(self, data, cuts):
        e = Engine({'a': '//*', 'b': '//*'}, handles=True)
        out = []
        start = 0
        for stop in cuts:
            out.extend(e.feed(data[start:stop]))
            start = stop
        out.extend(e.feed(data[start:]))
        out.extend(e.finish())
        values = [(r.node_id, r.query, r.xml) for r in out]
        for r in out:
            r.release()
        self.assertEqual(e.retention.bytes_live, 0)
        return values

    def test_every_cut_and_single_bytes(self):
        source = ('<r xmlns="u" xmlns:p="v" xml:lang="en">'
                  '<p:x p:a="&quot;&#9;&#10;&#13;">甲&amp;乙&#13;'
                  '<![CDATA[<>&]]><!-- ignored --><?pi ignored?>'
                  '<z xmlns=""/><p:y xmlns:p="w"/></p:x></r>')
        expected = self.parse(source.encode(), [])
        for encoding in ('utf-8', 'utf-16', 'utf-16-be', 'utf-16-le'):
            data = ('<?xml version="1.0" encoding="%s"?>' % ('utf-8' if encoding == 'utf-8' else 'utf-16') + source).encode(encoding)
            for i in range(len(data) + 1):
                self.assertEqual(self.parse(data, [i, i]), expected)
            self.assertEqual(self.parse(data, range(len(data) + 1)), expected)
        root = ET.fromstring(expected[0][2])
        self.assertEqual(root[0].text, '甲&乙\r<>&')
        self.assertEqual(root[0].attrib['{v}a'], '"\t\n\r')
        self.assertEqual(ET.fromstring(expected[2][2]).tag, '{v}x')

    def test_overlap_release_and_read_leases(self):
        for order in ('outer', 'inner', 'interleaved'):
            e = Engine({'a': '//x', 'b': '//x'}, handles=True)
            data = b'<x>' * 24 + b'a' * (256 * 1024) + b'</x>' * 24
            handles = e.feed(data) + e.finish()
            expected = [h.xml.encode() for h in handles]
            readers = [h.iter_bytes(997) for h in handles]
            prefixes = [next(r) for r in readers]
            indices = list(range(len(handles)))
            if order == 'inner': indices.reverse()
            if order == 'interleaved': indices = indices[::2] + indices[1::2]
            for i in indices:
                self.assertEqual(b''.join(handles[i].iter_bytes(31)), expected[i])
                handles[i].release()
                handles[i].release()
                with self.assertRaises(ValueError): handles[i].iter_bytes()
            for i in indices:
                self.assertEqual(prefixes[i] + b''.join(readers[i]), expected[i])
            self.assertEqual(e.retention.bytes_live, 0)
            self.assertLessEqual(e.retention.peak_bytes, len(data) + len(expected[0]))

    def test_reader_survives_error_and_close(self):
        for suffix in (b'</bad>', b'<!DOCTYPE x>', b'\xff'):
            e = Engine({'q': '//x'}, handles=True)
            h, = e.feed(b'<r><x>abc&amp;def</x>')
            reader = h.iter_bytes(2)
            first = next(reader)
            h.release()
            with self.assertRaises(ValueError): e.feed(suffix)
            self.assertFalse(e.document_valid)
            self.assertEqual(h.confirmation, 'subtree_closed')
            self.assertEqual(first + b''.join(reader), b'<x>abc&amp;def</x>')
            self.assertEqual(e.retention.bytes_live, 0)
            with self.assertRaises(ValueError): e.finish()
        e = Engine({'q': '//x'}, handles=True)
        h, = e.feed(b'<r><x>ok</x>')
        reader = h.iter_bytes()  # lease exists before first next()
        e.close(); h.release()
        self.assertEqual(b''.join(reader), b'<x>ok</x>')
        self.assertEqual(e.retention.bytes_live, 0)

    def test_cancellation_unblocks_and_releases(self):
        e = Engine({'outer': '/r', 'inner': '//x'}, handles=True)
        self.assertEqual(e.feed(b'<r><x>one</x>'), [])
        h, = e.cancel_query('outer')
        self.assertEqual(h.xml, '<x>one</x>')
        e.cancel_query('inner')
        reader = h.iter_bytes(); h.release()
        e.feed(b'<x>ignored</x></r>'); e.finish()
        self.assertEqual(b''.join(reader), b'<x>one</x>')
        self.assertEqual(e.retention.bytes_live, 0)
        e = Engine({'a': '//*', 'b': '//*'}, handles=True)
        e.feed(b'<r><x>' + b'z' * 50000)
        e.cancel_query('a')
        self.assertGreater(e.retention.bytes_live, 0)
        e.cancel_query('b')
        self.assertEqual(e.retention.bytes_live, 0)
        e.feed(b'</x></r>'); e.finish()

    def test_progress_and_abandoned_handles(self):
        e = Engine({'q': '//x'}, handles=True)
        e.feed(b'<r>')
        for _ in range(100):
            results = e.feed(b'<x>' + b'x' * 10000 + b'</x>')
            for h in results: h.release()
            self.assertEqual(e.retention.bytes_live, 0)
        h, = e.feed(b'<x>abandoned</x>')
        del h
        gc.collect()
        self.assertEqual(e.retention.bytes_live, 0)
        e.feed(b'</r>'); e.finish()

    def test_byte_callbacks_coalesce(self):
        e = Engine({str(i): '//*' for i in range(4)}, handles=True)
        e.feed(b'<x>' * 24)
        for _ in range(256 * 1024): e.feed(b'a')
        handles = e.feed(b'</x>' * 24) + e.finish()
        blocks = {id(b) for h in handles for b in h._payload.blocks}
        self.assertLessEqual(len(blocks), 18)
        for h in handles:
            digest = hashlib.sha256()
            for chunk in h.iter_bytes(): digest.update(chunk)
            self.assertEqual(digest.digest(), hashlib.sha256(h.xml.encode()).digest())
            h.release()
        self.assertEqual(e.retention.bytes_live, 0)

    def test_abort_pending_and_truncation(self):
        for bad in (b'</bad>', b''):
            e = Engine({'q': '//*'}, handles=True)
            e.feed(b'<r><x>done</x><y>unfinished')
            with self.assertRaises(ValueError):
                if bad: e.feed(bad)
                else: e.finish()
            gc.collect()
            self.assertEqual(e.retention.bytes_live, 0)
            self.assertFalse(e.results.pending)
            self.assertFalse(e.structure.stack)
            self.assertFalse(e.document_valid)

    def test_name_attribute_subset_and_terminal_confirmation(self):
        e = Engine({'a': "/r//p:x[@id='7']", 'b': '//p:x[@p:id="8"]'},
                   {'p': 'u'}, handles=True)
        out = e.feed(b'<r xmlns:p="u"><p:x id="7" p:id="8"/><p:x id="9"/></r>')
        self.assertEqual([h.query for h in out], ['a', 'b'])
        self.assertFalse(e.document_valid)
        e.finish()
        self.assertTrue(e.document_valid)
        self.assertEqual([h.confirmation for h in out], ['subtree_closed'] * 2)
        for h in out:
            for size in (0, -1, 'x'):
                with self.assertRaises(ValueError): h.iter_bytes(size)
            h.release()

    def test_reader_snapshot_during_later_appends(self):
        e = Engine({'outer': '/r', 'inner': '//x'}, handles=True)
        e.feed(b'<r><x>first</x><x>second')
        first, = e.cancel_query('outer')
        reader = first.iter_bytes(1)
        prefix = next(reader)
        first.release()
        second, = e.feed(b'a' * 40000 + b'</x></r>')
        second.release()
        e.finish()
        self.assertEqual(prefix + b''.join(reader), b'<x>first</x>')
        self.assertEqual(e.retention.bytes_live, 0)

    def test_invalid_xml_at_every_cut(self):
        for data in (b'<r><x>ok</x></bad>', b'<r><x>ok</x>',
                     b'<r xmlns:p=""><x/></r>',
                     b'<r xmlns:a="u" xmlns:b="u"><x a:k="1" b:k="2"/></r>',
                     b'<!DOCTYPE r SYSTEM "file:///unread"><r/>',
                     b'<r><x>ok</x>&unknown;</r>', b'<r><x>ok</x>\xff</r>'):
            for cut in range(len(data) + 1):
                e = Engine({'q': '//x'}, handles=True)
                delivered = []
                with self.assertRaises(ValueError):
                    delivered.extend(e.feed(data[:cut]))
                    delivered.extend(e.feed(data[cut:]))
                    delivered.extend(e.finish())
                self.assertFalse(e.document_valid)
                for h in delivered:
                    self.assertEqual(h.xml, '<x>ok</x>')
                    self.assertEqual(h.confirmation, 'subtree_closed')
                    h.release()
                self.assertEqual(e.retention.bytes_live, 0)
                with self.assertRaises(ValueError): e.feed(b'')
