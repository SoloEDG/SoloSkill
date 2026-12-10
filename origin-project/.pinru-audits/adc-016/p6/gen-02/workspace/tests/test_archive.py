import gzip
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from feedback.archive import ArchiveIssue, archive_events
from feedback.events import EventReader, encode
from feedback.replay import Replay
from feedback.workload import example


def member(text):
    return gzip.compress(text, mtime=0)


def corrupt_crc(compressed):
    return compressed[:-8] + bytes([compressed[-8] ^ 1]) + compressed[-7:]


def pack(members, padding=b""):
    wire = bytearray()
    segments = []
    for compressed in members:
        wire.extend(padding)
        segments.append({"offset": len(wire), "length": len(compressed)})
        wire.extend(compressed)
    return bytes(wire), {"segments": segments}


def raw_events(text):
    reader = EventReader()
    yield from reader.feed(text)
    reader.finish()


class ArchiveTests(unittest.TestCase):
    def test_replay_matches_raw_at_every_single_wire_cut(self):
        text = encode(example())
        chinese = text.index("上海".encode())
        impression_end = text.index(b"\n", text.index(b'"id": "a"'))
        label = text.index(b'"id": "lb"') + 5
        wire, manifest = pack(map(member, (text[:chinese+1], text[chinese+1:impression_end],
                                           text[impression_end:label], text[label:])), padding=b"\nPAD")
        expected = Replay(raw_events(text))
        issues = []
        for cut in range(len(wire) + 1):
            with self.subTest(cut=cut):
                actual = Replay(archive_events((wire[:cut], b"", wire[cut:]), manifest,
                                               on_issue=issues.append))
                for cutoff in (10, 20, 40):
                    self.assertEqual(actual.rows(cutoff), expected.rows(cutoff))
        self.assertEqual(list(archive_events((bytes([byte]) for byte in wire), manifest,
                                             on_issue=issues.append)), example())
        self.assertEqual(issues, [])

    def test_events_do_not_escape_before_each_trailer(self):
        records = example()[:2]
        first, second = encode(records[:1]), encode(records[1:])
        wire, manifest = pack([member(first + second[:15]), member(second[15:])])
        first_end = manifest["segments"][0]["length"]
        accepted, issues = [], []

        def chunks():
            yield wire[:first_end-8]
            self.assertEqual(accepted, [])
            yield wire[first_end-8:first_end]
            self.assertEqual(accepted, records[:1])
            yield wire[first_end:-8]
            self.assertEqual(accepted, records[:1])
            yield wire[-8:]

        for event in archive_events(chunks(), manifest, on_issue=issues.append):
            accepted.append(event)
        self.assertEqual(accepted, records)
        self.assertEqual(issues, [])

    def test_recovery_skips_valid_looking_residue_and_keeps_later_cross_segment_record(self):
        records = example()
        prefix = encode(records[:2] + records[3:4])
        orphan = encode(records[4:5])
        recovered = encode(records[5:8])
        wire, manifest = pack([member(prefix + b'{"unfinished":'), b"bad header",
                               corrupt_crc(member(b"\n" + orphan)), member(orphan[:17]),
                               member(b""), member(orphan[17:] + recovered[:33]),
                               member(recovered[33:])])
        issues = []
        actual = Replay(archive_events((bytes([byte]) for byte in wire), manifest, on_issue=issues.append))
        self.assertEqual(actual.rows(40), Replay(raw_events(prefix + recovered)).rows(40))
        self.assertEqual([(issue.segment, issue.start, issue.end) for issue in issues],
                         [(index, part["offset"], part["offset"] + part["length"])
                          for index, part in enumerate(manifest["segments"]) if index in (1, 2)])

    def test_failed_final_member_never_affects_version_or_label(self):
        records = example()
        prefix = encode(records[:2] + records[3:6] + records[6:7])
        crossing_label = encode(records[7:8])
        newer_feature = dict(records[0], id="new", effective=8, seen=8)
        wire, manifest = pack([member(prefix + crossing_label[:17]),
                               corrupt_crc(member(crossing_label[17:] + encode([newer_feature]) + b"bad\n"))])
        expected = Replay(raw_events(prefix)).rows(40)
        for cut in range(len(wire) + 1):
            with self.subTest(cut=cut):
                issues = []
                actual = Replay(archive_events((wire[:cut], wire[cut:]), manifest, on_issue=issues.append))
                self.assertEqual(actual.rows(40), expected)
                self.assertEqual(len(issues), 1)
                self.assertEqual(issues[0].segment, 1)
                self.assertIn("invalid gzip member", issues[0].reason)

    def test_bad_declared_members_have_exact_ranges_and_recover(self):
        text = encode(example()[:1])
        compressed = member(text)
        for bad, reason in ((compressed[:-1], "incomplete"),
                            (compressed[:-1] + bytes([compressed[-1] ^ 1]), "invalid gzip"),
                            (compressed + b"\x00", "trailing"),
                            (compressed + member(b""), "trailing")):
            with self.subTest(reason=reason, size=len(bad)):
                wire, manifest = pack([bad, member(b"\n" + text)])
                for chunks in ((wire,), (bytes([byte]) for byte in wire)):
                    issues = []
                    self.assertEqual(list(archive_events(chunks, manifest, on_issue=issues.append)), example()[:1])
                    self.assertEqual(len(issues), 1)
                    self.assertEqual((issues[0].start, issues[0].end), (0, len(bad)))
                    self.assertIn(reason, issues[0].reason)

    def test_transport_shortfall_rejects_range_even_when_trailer_was_read(self):
        first, last = map(lambda event: member(encode([event])), example()[:2])
        wire, manifest = pack([first, last + b"!", last])
        for count in (0, 1, len(last)-1, len(last)):
            with self.subTest(count=count):
                issues = []
                self.assertEqual(list(archive_events([wire[:len(first)+count]], manifest,
                                                     on_issue=issues.append)), example()[:1])
                second_end = len(first) + len(last) + 1
                self.assertEqual(issues, [ArchiveIssue(1, len(first), second_end,
                                                       f"truncated segment: received {count} of {len(last)+1} bytes"),
                                          ArchiveIssue(2, second_end, len(wire),
                                                       f"truncated segment: received 0 of {len(last)} bytes")])

    def test_gap_resync_has_no_record_limit_and_counts_verified_bytes(self):
        prefix = encode(example()[:1]) + b"left"
        residue = b"x" * ((1 << 20) + 1) + b"\n"
        wire, manifest = pack([member(prefix), b"bad", member(residue + b"\xff\n")])
        issues = []
        with self.assertRaisesRegex(ValueError, f"invalid event at byte {len(prefix) + len(residue)}"):
            list(archive_events([wire], manifest, on_issue=issues.append))
        self.assertEqual(len(issues), 1)

    def test_oversized_partial_record_only_fails_if_confirmed(self):
        text = encode(example()[:1])
        oversized = b"x" * ((1 << 20) + 1)
        wire, manifest = pack([member(oversized), b"bad", member(b"\n" + text)])
        issues = []
        self.assertEqual(list(archive_events([wire], manifest, on_issue=issues.append)), example()[:1])
        self.assertEqual(len(issues), 1)
        for ending in (b"", b"\n"):
            wire, manifest = pack([member(oversized), member(ending)])
            with self.assertRaisesRegex(ValueError, "record too long at byte 0"):
                list(archive_events([wire], manifest, on_issue=self.fail))

    def test_verified_text_still_requires_newline_and_manifest_is_checked_first(self):
        wire, manifest = pack([member(encode(example()[:1])[:-1])])
        with self.assertRaisesRegex(ValueError, "truncated record at byte 0"):
            list(archive_events([wire], manifest, on_issue=self.fail))
        for bad in ({}, {"segments": "not a list"}, {"segments": [None]},
                    {"segments": [{"offset": True, "length": 2}]},
                    {"segments": [{"offset": 2, "length": 0}]},
                    {"segments": manifest["segments"] * 2}):
            with self.subTest(manifest=bad), self.assertRaisesRegex(ValueError, "archive manifest"):
                list(archive_events(None, bad, on_issue=self.fail))
        self.assertEqual(list(archive_events([b"extra"], {"segments": []}, on_issue=self.fail)), [])

    def test_cli_replay_train_and_metrics_share_archive_input(self):
        text = encode(example())
        wire, manifest = pack([member(text[:49]), member(text[49:]), corrupt_crc(member(b"bad\n"))])
        with TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            for command in ("replay", "train", "metrics"):
                with self.subTest(command=command):
                    cli = [sys.executable, "-m", "feedback", command, "--cutoff", "40"]
                    raw = subprocess.run(cli, input=text, capture_output=True, check=True)
                    chunk = "1" if command == "replay" else "1000000000"
                    archived = subprocess.run(cli + ["--archive-manifest", str(path), "--chunk", chunk],
                                              input=wire, capture_output=True, check=True)
                    self.assertEqual(archived.stdout, raw.stdout)
                    self.assertIn(f"archive segment 2 bytes [{manifest['segments'][2]['offset']}, {len(wire)})".encode(),
                                  archived.stderr)
