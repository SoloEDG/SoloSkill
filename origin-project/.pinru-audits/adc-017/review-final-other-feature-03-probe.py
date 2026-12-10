"""Independent version provenance and training probes for the final feature-03 trial."""
import io
import json
import subprocess
import sys

from alignlab.data import Sample, SampleError, read_samples
from alignlab.train import Model, step


class OneCut(io.BytesIO):
    def __init__(self, source, cut):
        super().__init__(source)
        self.cut = cut

    def read(self, size=-1):
        until_cut = self.cut - self.tell()
        if until_cut > 0:
            size = min(size, until_cut)
        return super().read(size)


def stream(records):
    return "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":"))+"\r\n"
                   for row in records).encode()


def run():
    frame = (0.25, -0.75)
    base = {
        "id":"base", "frames":[frame]*7,
        "annotations":[{"id":"左","label":1,"start":1,"end":3},
                       {"id":"右","label":2,"start":3,"end":5},
                       {"id":"尾","label":1,"start":6,"end":7}],
    }
    sibling = {
        "id":"branch", "parent":"base",
        "edits":[{"start":3,"end":3,"frames":[[0.5,-0.5]]}],
    }
    deletion = {
        "id":"delete", "parent":"base",
        "edits":[{"start":1,"end":3,"frames":[]}],
    }
    original, retained, dropped = list(read_samples(io.BytesIO(stream((base,sibling,deletion)))))
    expected_keys = ["base","branch","delete"]
    assert [sample.key for sample in (original,retained,dropped)] == expected_keys
    assert original.labels == retained.labels == (1,2,1) and dropped.labels == (2,1)
    assert tuple(retained.frames) == (frame,)*3 + ((0.5,-0.5),) + (frame,)*4
    assert tuple(dropped.frames) == (frame,)*5
    payload = stream((base,sibling,deletion))
    for cut in range(1,len(payload)):
        result = list(read_samples(OneCut(payload,cut)))
        assert [(s.key, tuple(s.frames), s.labels) for s in result] == [
            (s.key, tuple(s.frames), s.labels) for s in (original,retained,dropped)
        ]

    bad = {"id":"bad","parent":"base","edits":[{"start":2,"end":3,"frames":[frame]}]}
    bad_input = stream((base,bad,sibling))
    for cut in range(1,len(bad_input)):
        gen = read_samples(OneCut(bad_input,cut))
        old = next(gen)
        try:
            next(gen)
        except SampleError:
            assert old.key=="base" and old.labels==(1,2,1) and tuple(old.frames)==(frame,)*7
        else:
            raise AssertionError("equal-valued replacement was wrongly accepted")

    model = Model.initialize(2,3,19)
    explicit = tuple(Sample(s.key, tuple(s.frames), s.labels, s.weight, s.cohort)
                     for s in (original,retained,dropped))
    from_versions, out_versions = step(model,(original,retained,dropped))
    from_flat, out_flat = step(model,explicit)
    assert from_versions == from_flat and out_versions == out_flat
    cli = [sys.executable,"-m","alignlab","train","--width","2","--vocab","3",
           "--version","base"]
    failure = subprocess.run(cli,input=bad_input,capture_output=True)
    print("mixed stream selecting old version", failure.returncode,failure.stderr.decode().strip())
    check = subprocess.run(cli,input=payload,capture_output=True,check=True)
    assert json.loads(check.stdout)["steps"][0]["used"]==["base"]
    print("independent split cases", len(payload)-1, len(bad_input)-1,
          "flat training match", from_versions==from_flat)


if __name__ == "__main__":
    run()
