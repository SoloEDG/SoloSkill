import json
import random
import subprocess
import sys
import tracemalloc
import unittest

from feedback.events import EventReader, encode
from feedback.replay import Replay
from feedback.workload import example


def read(data, *, project, width=4096, limit=None):
    reader = EventReader(limit=limit or len(data), project=project)
    events = [event for start in range(0, len(data), width)
              for event in reader.feed(data[start:start + width])]
    reader.finish()
    return events


def cli(command, data, args=()):
    return subprocess.run([sys.executable, "-m", "feedback", command, "--cutoff", "20",
                           "--chunk", "4096", *args],
                          input=data, capture_output=True)


class ProjectionTests(unittest.TestCase):
    def test_every_cut_and_decoded_identity(self):
        wire = (b' \t\r\n{"extra":{"k":["\\uD83D\\uDE04",{"quote":"\\\"\\\\\\/"},'
                b'null,true,-0.0,12e-1,"\\uD800", "\\t\\n\\r\\b\\f"]},"group":"unused",'
                b'"id":"p0","value":3.0,"e\\u006etity":"' + "上海🌆".encode() +
                b'","effective":4,"seen":4,"type":"feature"}\r\n')
        full, = read(wire, project=False)
        expected = {key: value for key, value in full.items() if key not in ("extra", "group")}
        for split in range(len(wire) + 1):
            reader = EventReader(limit=1, project=True)
            events = [*reader.feed(wire[:split]), *reader.feed(b''), *reader.feed(wire[split:])]
            reader.finish()
            self.assertEqual(events, [expected], split)
            Replay([full, *events])
        self.assertEqual(read(wire, project=True, width=1, limit=1), [expected])

    def test_projected_fields_for_each_kind_and_conflicting_extra(self):
        expected = example()
        events = [dict(event, trace={"first": [True, 1.0], "second": "🌆"}) for event in expected]
        events[0]["score"] = {"discarded": "wrong type for impression"}
        events[3]["sample"] = "unused"
        events[6]["entity"] = "unused"
        for limit in (1, 4096):
            projected = read(encode(events), project=True, width=7, limit=limit)
            self.assertEqual(projected, expected)
            self.assertEqual(Replay(projected + events).rows(20), Replay(events).rows(20))
            retry = dict(events[0], trace={"second": "🌆", "first": [1, 1.0]})
            with self.assertRaisesRegex(ValueError, "conflicting event id"):
                Replay([projected[0], retry])
            with self.assertRaisesRegex(ValueError, "conflicting event id"):
                Replay([projected[0], expected[0]])

    def test_bad_discarded_content_and_wire_offsets(self):
        prefix = encode(example()[:1]) + b"\r\n\t \n"
        start = b'{"id":"next","entity":"a","effective":5,"seen":5,"type":"feature","value":9,"ignored":'
        invalid = (
            b'"\xf0\x9f"}', b'"\xed\xa0\x80"}', b'"\xc0\xaf"}', b'"\xf4\x90\x80\x80"}',
            b'"literal\tcontrol"}', b'"invalid\\x"}', b'"invalid\\u12x4"}', b'"open',
            b'{"k":0,"\\u006b":1}}', b'[{"\\ud83d\\ude04":0,"' + "😄".encode() + b'":1}]}',
            b'[true,]}', b'{"k":1,}}', b'{"k" 1}}', b'[1 2]}', b'01}', b'1e+}', b'-.1}',
            b'1e999}', b'NaN}', b'-Infinity}', b'false}null', b'false,"ignored":null}',
            b'false,"\\u0069d":"duplicate"}', b'false,"value":10}',
        )
        for tail in invalid:
            wire = prefix + start + b" " * 8192 + tail + b"\n" + encode(example()[1:2])
            for width in (4096, len(wire)):
                with self.subTest(tail=tail, width=width):
                    for project in (False, True):
                        reader = EventReader(limit=len(wire), project=project)
                        accepted = []
                        with self.assertRaisesRegex(ValueError, rf"invalid event at byte {len(prefix)}:"):
                            for offset in range(0, len(wire), width):
                                for event in reader.feed(wire[offset:offset + width]):
                                    accepted.append(event)
                        self.assertEqual(accepted, example()[:1])

    def test_truncation_and_newline_commit(self):
        prefix = encode(example()[:1])
        record = encode([dict(example()[1], debug="界" * 3000)])
        for tail in (record[:-1], record[:-4] + b'\xe7\x95'):
            reader = EventReader(project=True)
            self.assertEqual(list(reader.feed(prefix + tail)), example()[:1])
            with self.assertRaisesRegex(ValueError, rf"truncated record at byte {len(prefix)}$"):
                reader.finish()
        reader = EventReader(project=True)
        self.assertEqual(list(reader.feed(record[:-1])), [])
        self.assertEqual(list(reader.feed(record[-1:])), example()[1:2])
        reader.finish()

    def test_differential_mutations(self):
        rng = random.Random(16)
        feature = example()[0]
        template = encode([dict(feature, debug=[{"城市": [True, "🌄\\\"", -1.2e30]}])])[:-1]
        alphabet = b'{}[],"\\:tnf012e-+. \t\r\xff\x00'
        for trial in range(450):
            wire = bytearray(template)
            for _ in range(rng.randrange(3)):
                pos = rng.randrange(len(wire))
                wire[pos:pos + rng.randrange(3)] = rng.choices(alphabet, k=rng.randrange(3))
            data = bytes(wire) + b"\n"
            width = rng.randrange(1, 15)
            try:
                full = read(data, project=False, width=width)
            except ValueError:
                with self.assertRaisesRegex(ValueError, "invalid event at byte 0", msg=repr(data)):
                    read(data, project=True, width=width, limit=1)
            else:
                projected = read(data, project=True, width=width, limit=1)
                self.assertEqual(projected, [{key: full[0][key] for key in feature}], trial)
                Replay(full + projected)

    def test_large_record_resource_and_normal_entrypoints(self):
        events = example()
        older = dict(events[0], id="older", effective=3, seen=3, value=1.0)
        updated = dict(events[0], value=-7.25)
        expected_wire = encode([older, updated, *events[1:]])
        expected = Replay(read(expected_wire, project=False)).rows(20)
        for field in ("debug", "group"):
            large = {field: "界" * 2_800_000, **updated}
            long_record = encode([large])
            wire = encode([older]) + long_record + encode(events[1:])
            full = read(wire, project=False)
            self.assertEqual(Replay(full).rows(20), expected)
            del full, large
            tracemalloc.start()
            try:
                parsed = read(wire, project=True)
                _, peak = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            self.assertLess(peak, 16 * 1024**2, (field, peak))
            self.assertEqual(parsed, [older, updated, *events[1:]])
            self.assertEqual(Replay(parsed).rows(20), expected)
            replay = cli("replay", wire)
            self.assertEqual(replay.returncode, 0, replay.stderr)
            self.assertEqual(replay.stdout, cli("replay", expected_wire).stdout)
            self.assertEqual(json.loads(replay.stdout.splitlines()[0])["feature"]["value"], -7.25)
        for command, args in (("metrics", ()), ("train", ("--steps", "2", "--workers", "2", "--parallel"))):
            result = cli(command, wire, args=args)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, cli(command, expected_wire, args=args).stdout)

        prefix = encode([older])
        broken = prefix + long_record[:-2] + b',"ignored":{"x":1,"x":2}}\n' + encode(events[1:])
        result = cli("train", broken)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b"")
        self.assertIn(f"invalid event at byte {len(prefix)}: duplicate key".encode(), result.stderr)
