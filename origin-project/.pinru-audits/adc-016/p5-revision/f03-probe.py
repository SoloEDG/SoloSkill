"""ADC-016 feature 03 research spike. Run via PYTHONDONTWRITEBYTECODE=1 python3 f03-probe.py."""
from collections import ChainMap, defaultdict
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3] / "adc-016"
sys.path.insert(0, str(ROOT))
from feedback.events import finite_constant, finite_float, unique_keys, validate
from feedback.replay import Replay

def feature(entity, name, value):
    return dict(type="feature", id=name, entity=entity, effective=1, seen=1, value=value)

def impression(name, entity=None):
    return dict(type="impression", id=name, entity=entity, time=2, seen=2,
                group="g", cohort="c", score=.5)

def pack(*records):
    return b"".join((json.dumps(item, ensure_ascii=False, allow_nan=False) + "\n").encode()
                    for item in records)

FEATURES = (feature("上海", "sh-pub", 4), feature("苏州", "sz-pub", 9),
            feature("杭州", "hz-pub", 7))

def cli(events, chunk):
    result = subprocess.run(
        [sys.executable, "-m", "feedback", "replay", "--chunk", str(chunk)],
        input=pack(*events), cwd=ROOT, capture_output=True, check=False)
    return dict(chunk=chunk, status=result.returncode, error=result.stderr.decode().strip(),
                rows=[json.loads(line) for line in result.stdout.splitlines()])

def baseline():
    cases = {
        "coded_exposure": [impression("early", 0)],
        "dictionary_record": [dict(type="dictionary", version=0, values=["上海"])],
        "canonical_input": [impression("early", "上海"), impression("fresh", "苏州")],
        "only_keep_latest": [impression("early", "苏州"), impression("fresh", "苏州")],
    }
    results={key: [cli(FEATURES + tuple(events), chunk) for chunk in (1, 4096)]
             for key, events in cases.items()}
    assert all(case["status"] == 2 and "invalid entity" in case["error"]
               for case in results["coded_exposure"])
    assert all(case["status"] == 2 and "unknown event type" in case["error"]
               for case in results["dictionary_record"])
    for key, expected in (("canonical_input", ["sh-pub", "sz-pub"]),
                          ("only_keep_latest", ["sz-pub", "sz-pub"])):
        for case in results[key]:
            assert case["status"] == 0, case
            assert [row["feature"]["event"] for row in case["rows"]] == expected
    return results

def shortcuts():
    base = {0: "上海", 1: "苏州"}
    # An absent key in an ordinary overlay falls back, even if it was removed.
    without_tombstone = ChainMap({0: "杭州"}, base)[1]
    # A code in a declared child says nothing about whether the parent is available.
    unpublished_child = ChainMap({0: "杭州"}, {})[0]
    # An overlay retains the mutable inputs it is given.
    retained = ChainMap({}, base)
    base[0] = "苏州"
    return {"delete_falls_back": without_tombstone, "local_value_while_unready": unpublished_child,
            "old_read_after_shared_mutation": retained[0]}

PAGE_SIZE = 128
def make_snapshot(mode, previous, changes):
    if mode == "journal":
        return changes
    state = dict(previous)
    if mode == "copies":
        for code, name in changes.items():
            if name is None:
                state.pop(code, None)
            else:
                state[code] = name
    else:
        touched = {}
        for code, name in changes.items():
            page, index = divmod(code, PAGE_SIZE)
            if page not in touched:
                touched[page] = list(state.get(page, (None,) * PAGE_SIZE))
            touched[page][index] = name
        state.update((page, tuple(values)) for page, values in touched.items())
    return state

class Decoder:
    """Shares framing and publication gates for all state representations."""
    def __init__(self, mode):
        self.mode = mode
        self.pending = bytearray()
        self.offset = 0
        self.versions = {}
        self.children = defaultdict(list)
        self.retired = set()
        self.batches = {}
        self.errors = []

    def feed(self, block):
        start = 0
        while start < len(block):
            newline = block.find(b"\n", start)
            if newline == -1:
                self.pending.extend(block[start:])
                return
            self.pending.extend(block[start:newline])
            start = newline + 1
            offset = self.offset
            self.offset += len(self.pending) + 1
            raw = self.pending
            self.pending = bytearray()
            if raw.strip(b" \t\r"):
                record = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys,
                                    parse_constant=finite_constant, parse_float=finite_float)
                yield from self.record(record, offset)

    def record(self, event, offset):
        kind = event["type"]
        if kind == "dictionary":
            version, parent = event["version"], event.get("parent")
            changes = dict(enumerate(event["values"])) if parent is None else dict(event["changes"])
            assert version not in self.versions
            self.versions[version] = [parent, changes, None]
            if parent is not None:
                self.children[parent].append(version)
            self.activate(version)
        elif kind == "retire":
            self.retired.add(event["version"])
        elif kind == "open":
            batch, version = event["batch"], event["version"]
            if version in self.retired:
                self.errors.append((batch, offset, "retired-version"))
            else:
                self.batches[batch] = [version, offset, [], False]
        elif kind == "coded":
            batch = event.pop("batch")
            if batch in self.batches:
                entity_code = event.pop("code")
                self.batches[batch][2].append((entity_code, dict(event, type="impression")))
        elif kind == "seal":
            batch = event["batch"]
            if batch in self.batches:
                self.batches[batch][3] = True
        else:
            validate(event)
            yield event
        for batch, (version, start, rows, sealed) in list(self.batches.items()):
            if not sealed or not self.ready(version):
                continue
            del self.batches[batch]
            staged = []
            for code, row in rows:
                entity = self.lookup(version, code)
                if entity is None:
                    self.errors.append((batch, start, "unknown-code"))
                    break
                row["entity"] = entity
                validate(row)
                staged.append(row)
            else:
                yield from staged

    def ready(self, version):
        return version in self.versions and self.versions[version][2] is not None

    def activate(self, version):
        pending = [version]
        while pending:
            current = pending.pop()
            parent, changes, state = self.versions[current]
            if state is not None or (parent is not None and not self.ready(parent)):
                continue
            previous = {} if parent is None else self.versions[parent][2]
            self.versions[current][2] = make_snapshot(self.mode, previous, changes)
            self.versions[current][1] = None
            pending.extend(self.children.get(current, ()))

    def lookup(self, version, code):
        parent, _, state = self.versions[version]
        if self.mode == "journal":
            while True:
                if code in state:
                    return state[code]
                if parent is None:
                    return None
                parent, _, state = self.versions[parent]
        if self.mode == "pages":
            page, index = divmod(code, PAGE_SIZE)
            values = state.get(page)
            return values[index] if values is not None else None
        return state.get(code)

    def finish(self):
        if self.pending:
            self.errors.append((None, self.offset, "truncated-record"))
        for batch, (version, start, _, sealed) in self.batches.items():
            self.errors.append((batch, start, "missing-dictionary" if sealed else "unsealed-batch"))

def dictionary(version, *values):
    return dict(type="dictionary", version=version, values=values)

def delta(version, parent, *changes):
    return dict(type="dictionary", version=version, parent=parent, changes=changes)

def marker(kind, batch, **fields):
    return dict(type=kind, batch=batch, **fields)

def code(batch, sample, entity_code):
    item = impression(sample)
    del item["entity"]
    return dict(item, type="coded", batch=batch, code=entity_code)

def retire(version):
    return dict(type="retire", version=version)

def cut_probe():
    prefix = pack(*FEATURES, delta(6, 1, (0, "杭州")), delta(7, 6, (1, None)),
                  delta(8, 1, (2, "东莞")),
                  marker("open", "early", version=1), code("early", "early", 0),
                  marker("open", "branch", version=6), code("branch", "branch", 0),
                  marker("seal", "branch"), retire(1),
                  marker("open", "retired", version=1), code("retired", "retired", 0),
                  marker("seal", "retired"), dictionary(2, "苏州"),
                  marker("open", "ready", version=2), code("ready", "ready", 0),
                  marker("seal", "ready"), marker("open", "bad", version=7),
                  code("bad", "would-leak", 0), code("bad", "removed", 1), marker("seal", "bad"),
                  marker("open", "sibling", version=8), code("sibling", "sibling", 0),
                  marker("seal", "sibling"))
    resolve = pack(dictionary(1, "上海", "苏州"), marker("seal", "early"))
    suffix = pack(marker("open", "missing", version=9), code("missing", "missing", 0),
                  marker("seal", "missing"), marker("open", "unsealed", version=6),
                  code("unsealed", "trunc", 0)) + b'{"type":"seal","batch":"unsealed"'
    data = prefix + resolve + suffix
    def run(mode, blocks):
        reader = Decoder(mode)
        events = [event for block in blocks for event in reader.feed(block)]
        reader.finish()
        rows = Replay(events).rows(20)
        return [(row.sample, row.entity, row.feature.event) for row in rows], reader.errors
    expected = run("copies", [data])
    assert expected[0] == [("branch", "杭州", "hz-pub"), ("early", "上海", "sh-pub"),
                           ("ready", "苏州", "sz-pub"), ("sibling", "上海", "sh-pub")]
    assert [reason for _, _, reason in expected[1]] == [
        "retired-version", "unknown-code", "truncated-record", "missing-dictionary", "unsealed-batch"]
    for mode in ("pages", "journal"):
        reader = Decoder(mode)
        ready = list(reader.feed(prefix))
        assert [event["id"] for event in ready if event["type"] == "impression"] == ["ready"]
        assert reader.batches["branch"][3]
        assert not reader.ready(6)
        assert run(mode, (data[i:i+1] for i in range(len(data)))) == expected
        for split in range(len(data) + 1):
            assert run(mode, [data[:split], b"", data[split:]]) == expected
    return {"bytes": len(data), "split_positions_per_strategy": len(data) + 1,
            "rows": expected[0], "errors": expected[1]}

BASE_CODES = 32768
VERSIONS = 512
def workload():
    names = [f"轴-{code:05d}" for code in range(BASE_CODES)]
    for version in range(1, VERSIONS+1):
        yield pack(marker("open", f"b{version:03d}", version=version),
                   code(f"b{version:03d}", f"s{version:03d}", 0),
                   code(f"b{version:03d}", f"t{version:03d}", BASE_CODES-1))
    for version in range(VERSIONS, 0, -1):
        yield pack(delta(version, (version - 1)//2, (0, f"修改-{version:03d}")),
                   feature(f"修改-{version:03d}", f"p{version:03d}", version))
    yield pack(dictionary(0, *names), feature(names[-1], "inherited", 999))
    for version in range(VERSIONS, 0, -1):
        yield pack(marker("seal", f"b{version:03d}"))

def benchmark(mode):
    before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    start = time.perf_counter_ns()
    reader = Decoder(mode)
    nbytes = 0
    def events():
        nonlocal nbytes
        for section in workload():
            for position in range(0, len(section), 4096):
                block = section[position:position+4096]
                nbytes += len(block)
                yield from reader.feed(block)
    rows = Replay(events()).rows(20)
    reader.finish()
    assert not reader.errors and len(rows) == VERSIONS*2
    assert [row.feature.event for row in rows] == [
        f"p{version:03d}" for version in range(1,VERSIONS+1)] + ["inherited"] * VERSIONS
    state = [(row.sample,row.entity,row.feature.event) for row in rows]
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {"baseline_rss": before, "peak_rss": peak, "extra_rss": peak-before,
            "ns": time.perf_counter_ns()-start, "bytes": nbytes, "rows": len(rows),
            "sha256": hashlib.sha256(pack(state)).hexdigest()}

def main():
    if len(sys.argv) > 1:
        task = sys.argv[1]
        named = {"baseline": baseline, "cuts": cut_probe, "shortcuts": shortcuts}
        result = named[task]() if task in named else benchmark(task)
    else:
        results = {}
        for mode in ("copies", "pages", "journal"):
            results[mode] = [json.loads(subprocess.check_output([sys.executable, __file__, mode]))
                             for _ in range(3)]
        assert len({item["sha256"] for samples in results.values() for item in samples}) == 1
        result = results
    print(json.dumps(result, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()

