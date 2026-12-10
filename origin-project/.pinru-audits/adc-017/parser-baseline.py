import io
import json
import math
from pathlib import Path
import runpy
import subprocess
import sys

from alignlab.data import Sample, encode_samples, read_samples
from alignlab.train import Model, step

here = Path(__file__).resolve().parent
runs = runpy.run_path(here/"parser-runs.py")
clock = runpy.run_path(here/"parser-clock.py")


def cli_train(wire, width, *, success):
    done = subprocess.run([sys.executable,"-m","alignlab","train","--chunk","1",
                           "--width",str(width),"--vocab","3"],input=wire,
                          capture_output=True)
    assert (done.returncode == 0) == success, done.stderr
    return {"status":done.returncode,"stderr":done.stderr.decode().strip(),
            "stdout":json.loads(done.stdout) if success else done.stdout.decode()}


def gen02():
    fixture = ((1,(0.375,1.0)),(3,(1.0,-0.125)),(2,(0.75,0.25)))
    sample = Sample("样本",tuple(row for n,row in fixture for _ in range(n)),runs["LABELS"])
    packed = runs["packet"](fixture)
    options = Model(runs["PARAMS"], ((0.,)*3,)*3)
    updated, report = step(options, [sample])
    expected = runs["power"](fixture)
    error = max(abs(x+y) for x,y in zip(expected[1], [x for row in updated.velocity for x in row]))
    assert abs(expected[0]+report["loss"]) < 1e-13
    assert error < 1e-13
    long = ((1,fixture[0][1]),(96000,fixture[1][1]),(2,fixture[2][1]))
    full = Sample("样本",tuple(row for n,row in long for _ in range(n)),runs["LABELS"])
    normal_size = len(encode_samples([full]))
    rec_limit = None
    try:
        next(read_samples(io.BytesIO(encode_samples([full]))))
    except ValueError as exc:
        rec_limit = str(exc)
    actual, meta = step(options,[full])
    flat = [v for row in actual.velocity for v in row]
    out = runs["power"](long)
    print(json.dumps({"task":"gen-02","compact":cli_train(packed,2,success=False),
                      "dense":cli_train(encode_samples([sample]),2,success=True),
                      "small_gradient_delta":error,"dense_long_bytes":normal_size,
                      "dense_input_limit":rec_limit,"long_loss_delta":abs(meta["loss"]+out[0]),
                      "long_model_gradient_delta":max(abs(x+y) for x,y in zip(out[1],flat))}))


def feature06():
    case = (8,0,28,8,[1,5,7],[(1,2),(1,12),(1,12),(13,13)],[5,0,3])
    equivalent = clock["cuts"](case)
    sample = Sample("clock",tuple((v,) for _,v in equivalent),(1,))
    nonzero = (*case[:-1],[5,2,3])
    assert clock["cuts"](nonzero) == ["ambiguous",0]
    print(json.dumps({"task":"feature-06","wire":cli_train(clock["wire"](case),1,success=False),
                      "dense":cli_train(encode_samples([sample]),1,success=True),
                      "first_unstable_window":clock["cuts"](nonzero)[1]}))


gen02()
feature06()


def feature03():
    edits=runpy.run_path(here/"parser-edits.py")
    base,versions=edits["examples"]()
    frames, labels=edits["pieces"](base,versions,"sibling")
    sibling=Sample("sibling",frames,tuple(token for _,token in labels))
    legacy=cli_train(encode_samples([sibling]),1,success=True)
    raw=cli_train(edits["wire"](base,versions),1,success=False)
    same_values=edits["pieces"](base,versions,"repair")[0] == base.frames
    assert same_values and edits["pieces"](base,versions,"broken") is None
    print(json.dumps({"task":"feature-03","wire":raw,"intact_explicit_reference":legacy,
                      "same_values_after_replacement":same_values,
                      "broken_view_is_accepted":False}))


feature03()
