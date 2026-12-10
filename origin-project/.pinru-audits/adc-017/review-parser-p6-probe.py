"""Read-only independent checks of the isolated parser solutions."""
import hashlib
import itertools
import json
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile

AUDIT = Path(__file__).resolve().parent


def metadata(task):
    return json.loads((AUDIT / "p6" / task / "meta.json").read_text())


def encode(value):
    return (json.dumps(value, ensure_ascii=False) + "\n").encode()


def cli(work, args, payload, measured=False):
    command = [sys.executable, "-m", "alignlab", *args]
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    if not measured:
        run = subprocess.run(command, cwd=work, env=env, input=payload,
                             capture_output=True, check=False)
        return run.returncode, run.stdout, run.stderr
    with tempfile.TemporaryFile() as source, tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as err:
        source.write(payload)
        source.seek(0)
        with subprocess.Popen(command, cwd=work, env=env, stdin=source, stdout=output, stderr=err) as child:
            _, status, usage = os.wait4(child.pid, 0)
            child.returncode = os.waitstatus_to_exitcode(status)
        output.seek(0)
        err.seek(0)
        assert child.returncode == 0, err.read().decode()
        rss = usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024)
        return json.load(output), rss


def load_verified(task):
    meta = metadata(task)
    run = AUDIT / "p6" / task
    manifest = json.loads((AUDIT / "manifest.json").read_text())
    prompt = (AUDIT / "parser-drafts" / f"{task}.txt").read_text().strip()
    assert meta["exit"] == 0
    assert manifest["snapshotSha256"] == meta["baselineSha256"]
    assert hashlib.sha256(prompt.encode()).hexdigest() == meta["promptBodySha256"]
    assert (run / "prompt.txt").read_text().partition("\n\n")[2].strip() == prompt
    return meta["workspace"]


def clock():
    work = load_verified("feature-06")
    sys.path.insert(0, work)
    from alignlab.counter import recover_windows, CounterConflict

    def brute(begin, end, period, window, counters, intervals, values):
        domains = [tuple(t for t in range(begin, end) if t % period == value) for value in counters]
        answers = []
        for path in itertools.product(*domains):
            offsets = [b - a for a, b in zip([begin, *path], [*path, end])]
            if not all(lo <= gap <= hi for gap, (lo, hi) in zip(offsets, intervals)):
                continue
            windows = {}
            for t, v in zip(path, values):
                index = (t - begin) // window
                windows[index] = windows.get(index, 0) + v
            answers.append(windows)
        if not answers:
            return "contradiction"
        for index in sorted(set().union(*answers)):
            if len({result.get(index) for result in answers}) > 1:
                return "ambiguous", index
        return sorted(answers[0].items())

    def segment(begin, end, period, window, counters, intervals, values):
        return dict(start=begin, end=end, window=window, period=period,
                    observations=[[tick, [value]] for tick, value in zip(counters, values)],
                    gaps=[list(gap) for gap in intervals])

    rng = random.Random(1706)
    accepted = ambiguous = contradictory = 0
    for i in range(3000):
        begin = rng.randrange(-5, 5)
        end = begin + rng.randrange(1, 15)
        window = rng.randrange(1, 6)
        period = rng.randrange(1, 8)
        count = rng.randrange(5)
        known = sorted(rng.randrange(begin, end) for _ in range(count))
        counters = [time % period for time in known]
        if i % 4 == 0:
            counters = [rng.randrange(period) for _ in range(count)]
        gaps = [b - a for a, b in zip([begin, *known], [*known, end])]
        intervals = [(max(0, g - rng.randrange(4)), g + rng.randrange(4)) for g in gaps]
        values = [rng.randrange(-3, 4) for _ in counters]
        args = (begin, end, period, window, counters, intervals, values)
        expected = brute(*args)
        try:
            indexes, frames = recover_windows(segment(*args))
            observed = list(zip(indexes, [frame[0] for frame in frames]))
            accepted += 1
        except CounterConflict as err:
            if err.window_index is None:
                observed = "contradiction"
                contradictory += 1
            else:
                observed = "ambiguous", err.window_index
                ambiguous += 1
        assert observed == expected, (args, expected, observed)

    span = 10**24
    huge = segment(0, span, 8, 1, [1,7], [(1,1), (span-2, span-2), (1,1)], [2,3])
    assert recover_windows(huge) == ((1,span-1), ((2,), (3,)))
    print(json.dumps({"accepted": accepted, "ambiguous": ambiguous, "contradictory": contradictory,
                      "sparse_span": span}))

    def packet(key, timing):
        return encode(dict(id=key, segment=timing, weight=1.25, labels=[1]))

    keep = packet("保留", segment(0,24,8,8,[1,2,3,7],
                               [(1,1),(1,10),(1,1),(4,12),(9,9)], [5,2,-2,3]))
    zero_ok = packet("零值保留", segment(0,16,8,8,[1,5,6],[(1,1),(4,12),(1,9),(2,2)],[2,0,-2]))
    zero_bad = packet("零值歧义", segment(0,32,8,8,[1,3,1],[(1,1),(10,18),(6,14),(7,7)],[5,0,3]))
    conflict = packet("矛盾", segment(0,8,4,4,[3],[(1,1),(5,7)],[3]))
    tail = packet("截断", segment(0,8,4,4,[0],[(0,0),(8,8)],[3]))[:-5]
    stable = keep + zero_ok
    for chunk in (1, 4, 17, 4096):
        args = ["train", "--chunk", str(chunk), "--width", "1", "--vocab", "3", "--workers", "1"]
        ref_status, ref, _ = cli(work, args, stable)
        status, got, error = cli(work, args, stable + zero_bad + conflict + tail)
        assert status == ref_status == 0 and got == ref, (status, error)
        assert json.loads(got)["steps"][0]["used"] == ["保留", "零值保留"]
        assert b"earliest uncertain window 1" in error and b"contradiction" in error

    times = [9 + 20*i for i in range(121)]
    values = [2-i%5 for i in range(121)]
    gaps = [b-a for a,b in zip([0,*times],[*times,2420])]
    original = segment(0,2420,32,32,[t%32 for t in times],[(g-3,g+3) for g in gaps],values)
    grouped = {}
    for time, value in zip(times, values):
        index = time//32
        grouped[index] = grouped.get(index,0) + value
    request = dict(id="large", segment=original, labels=[1,1,2], weight=2.5)
    payload = (json.dumps(request, separators=(",     ",": "))+"\n").encode()
    assert len(payload) > 4096
    status, inspected, error = cli(work, ["inspect","--chunk","4096"], payload)
    assert status == 0, error
    view = json.loads(inspected)
    assert view["window_indices"] == list(grouped)
    assert view["frame_values"] == [[value] for value in grouped.values()]
    args = ["train","--chunk","4096","--width","1","--vocab","3","--workers","1"]
    reference = {key:value for key,value in request.items() if key!="segment"}
    reference["frames"] = [[value] for value in grouped.values()]
    status, expected, error = cli(work,args,encode(reference))
    assert status == 0, error
    many = []
    for _ in range(3):
        actual, rss = cli(work,args,payload,measured=True)
        assert rss <= 20 * 2**20
        assert actual == json.loads(expected)
        many.append(rss)
    print(json.dumps({"full_training_equal": True, "windows": len(grouped), "peak_rss_bytes": many,
                      "chunk_sizes": [1, 4, 17, 4096], "input_bytes": len(payload)}))


def gen():
    work = load_verified("gen-02")
    frozen = AUDIT.parents[1] / "adc-017"
    features = [[0.375, 1], {"count": 96000, "features": [1, -0.125]},
                {"count": 2, "features": [0.75, 0.25]}]
    long_packet = dict(id="large", labels=[1,1,2], weight=2.25, segments=features)
    training = ["train","--chunk","4096","--width","2","--vocab","3","--workers","1"]
    model = {"format":1,"iteration":9,
             "weights":[[0.0,0.25,-0.125],[0.0,-0.5,0.25],[0.0,0.125,0.375]],
             "velocity":[[0.125,-0.25,0.25]]*3}
    with tempfile.TemporaryDirectory() as temporary:
        model_path = Path(temporary) / "model.json"
        model_path.write_text(json.dumps(model))
        reference = subprocess.run([sys.executable, "-", str(model_path)], cwd=frozen, text=True,
                                   capture_output=True, check=True, input='''import json
import sys
from alignlab.data import Sample
from alignlab.train import read_checkpoint, step
row = Sample("large", ((0.375,1),)+((1,-0.125),)*96000+((0.75,0.25),)*2, (1,1,2), 2.25)
m, r = step(read_checkpoint(sys.argv[1]),(row,))
print(json.dumps(dict(weights=m.weights,velocity=m.velocity,steps=[dict(iteration=m.iteration,**r)])))
''')
        expected = json.loads(reference.stdout)
        observed_rss = []
        for _ in range(3):
            got, rss = cli(work, training+["--model", str(model_path)], encode(long_packet), measured=True)
            assert rss <= 20 * 2**20
            observed_rss.append(rss)
            actual_metrics = got["steps"][0].copy()
            truth_metrics = expected["steps"][0].copy()
            errors = {"loss": abs(actual_metrics.pop("loss") - truth_metrics.pop("loss"))}
            assert actual_metrics == truth_metrics
            for name in ("weights","velocity"):
                errors[name] = max(abs(a-b) for row, ref in zip(got[name], expected[name])
                                   for a, b in zip(row, ref))
            assert max(errors.values()) <= 1e-6, errors

        mix = dict(id="组合",labels=[1,1,2],weight=2.25,
                   segments=[[0.375,1],{"count":3,"features":[1,-0.125]},{"count":2,"features":[0.75,0.25]}])
        dense = dict(id="组合",labels=[1,1,2],weight=2.25,
                     frames=[[0.375,1]]+[[1,-0.125]]*3+[[0.75,0.25]]*2)
        unreachable = dict(id="达不到",labels=[1,1,2],weight=4.0,
                           segments=[{"count":2,"features":[1,1]}])
        other = dict(id="普通",labels=[1],weight=1.25,frames=[[2,3],[4,5]])
        for chunk in (1,4,17,4096):
            args = ["train","--chunk",str(chunk),"--width","2","--vocab","3","--model",str(model_path)]
            status, actual, error = cli(work,args,encode(mix)+encode(unreachable)+encode(other))
            ref_status, reference, _ = cli(work,args,encode(dense)+encode(unreachable)+encode(other))
            assert status == ref_status == 0, error
            got, want = json.loads(actual), json.loads(reference)
            assert abs(got["steps"][0]["loss"] - want["steps"][0]["loss"]) <= 1e-12
            assert got["steps"][0]["used"] == ["组合","普通"]
            assert got["steps"][0]["unreachable"] == ["达不到"]
            assert got["steps"][0]["weight"] == 3.5
            for name in ("weights", "velocity"):
                assert all(abs(a-b) <= 1e-12 for row, ref in zip(got[name], want[name]) for a,b in zip(row,ref))

        checkpoint=Path(temporary)/"previous.json"
        for truncated in (
            b'{"id":"partial-count","segments":[{"count":12',
            b'{"id":"partial-feature","segments":[{"count":2,"features":[0.3',
        ):
            checkpoint.write_text("sentinel")
            status, output, error = cli(work,training+["--save",str(checkpoint)],encode(other)+truncated)
            assert status == 2 and not output and error
            assert checkpoint.read_text() == "sentinel"

    print(json.dumps({"long_frames": 96003, "max_abs_error": errors,
                      "peak_rss_bytes": observed_rss, "chunk_sizes": [1,4,17,4096],
                      "partial_count_and_feature": "no checkpoint publication",
                      "weighted_reachable_and_unreachable": True}))


if __name__ == "__main__":
    if sys.argv[1:] == ["gen"]:
        gen()
    else:
        clock()
