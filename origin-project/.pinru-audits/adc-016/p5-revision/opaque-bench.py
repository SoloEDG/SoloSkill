"""Measure a bounded exact large string comparison for the projection design."""
import codecs
import json
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time

WORDS = (32 << 20) // 3
CHUNK_UNITS = 4096 // 6
ESCAPED = b"\\u4e0a"
LITERAL = "上".encode()
DIFFERENT = "下".encode()


def fill(path, code, count, tail=b""):
    batch = code * CHUNK_UNITS
    with path.open("wb") as f:
        for _ in range(count // CHUNK_UNITS):
            f.write(batch)
        f.write(code * (count % CHUNK_UNITS) + tail)


def compare(encoded, literal):
    remainder = b""
    with encoded.open("rb") as left, literal.open("rb") as right:
        while True:
            chunk = left.read(4096)
            escaped = remainder + chunk
            split = len(escaped) - len(escaped) % 6
            letters = codecs.decode(escaped[:split], "unicode_escape").encode("utf-8")
            remainder = escaped[split:]
            if right.read(len(letters)) != letters:
                return False
            if not chunk:
                return not remainder and not right.read(1)


def child(mode, args):
    if mode == "base":
        passed = True
    else:
        left, right = map(Path,args)
        start = time.perf_counter_ns()
        if mode == "full":
            passed = codecs.decode(left.read_bytes(),"unicode_escape").encode() == right.read_bytes()
        else:
            passed = compare(left,right)
    print(json.dumps({"rss":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                      "same":passed,"ns":time.perf_counter_ns()-start if mode!="base" else None}))


def main():
    with tempfile.TemporaryDirectory() as path:
        directory = Path(path)
        escaped, literal, wrong = [directory/x for x in ("escaped","literal","wrong")]
        fill(escaped,ESCAPED,WORDS)
        fill(literal,LITERAL,WORDS)
        fill(wrong,LITERAL,WORDS-1,DIFFERENT)
        def check(mode,right):
            proc = subprocess.run([sys.executable,__file__,mode,str(escaped),str(right)],
                                  capture_output=True,text=True,check=True)
            return json.loads(proc.stdout)
        base = check("base",literal)
        samples = [check("bounded",literal) for _ in range(7)]
        conflict = check("bounded",wrong)
        full = check("full",literal)
        assert all(x["same"] for x in samples) and not conflict["same"] and full["same"]
        print(json.dumps({"baseline":base,"bounded_exact":samples,"late_conflict":conflict,
                          "whole_field":full,"wire_sizes":{x.name:x.stat().st_size for x in (escaped,literal,wrong)}},indent=2))


if __name__=="__main__":
    if len(sys.argv)>1:
        child(sys.argv[1],sys.argv[2:])
    else:
        main()
