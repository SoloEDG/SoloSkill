"""Independent exact dense-storage shortcut for feature-04 outside the project."""
from pathlib import Path
import hashlib
import json
import math
import os
import resource
import statistics
import struct
import subprocess
import sys
import tempfile
import time

AUDIT = Path(__file__).resolve().parent
PROJECT = AUDIT.parents[1] / "adc-017"


def native_spool(source):
    source = source.replace("#include <cmath>\n", "#include <cmath>\n#include <cstdio>\n#include <memory>\n")
    a = source.index("        // Alpha includes")
    b = source.index("        *loss = ", a)
    source = source[:a] + """        std::unique_ptr<FILE, decltype(&std::fclose)> spool(std::tmpfile(), &std::fclose);
        if (!spool) {
            return CTC_ALLOCATION_FAILED;
        }
        std::vector<LogWeight> alpha(states, unreachable);
        std::vector<LogWeight> next_alpha(states);
        alpha[0] = log_probabilities[0];
        if (states > 1) {
            alpha[1] = log_probabilities[symbols[1]];
        }
        if (std::fwrite(alpha.data(), sizeof(LogWeight), states, spool.get()) != states) {
            return CTC_ALLOCATION_FAILED;
        }
        for (size_t t = 1; t < frames; ++t) {
            const LogWeight* previous = alpha.data();
            for (size_t s = 0; s < states; ++s) {
                LogWeight incoming = previous[s];
                if (s > 0) {
                    incoming = log_add(incoming, previous[s - 1], scale);
                }
                if (can_skip(symbols, s)) {
                    incoming = log_add(incoming, previous[s - 2], scale);
                }
                next_alpha[s] = incoming + log_probabilities[t * vocab + symbols[s]];
            }
            alpha.swap(next_alpha);
            if (std::fwrite(alpha.data(), sizeof(LogWeight), states, spool.get()) != states) {
                return CTC_ALLOCATION_FAILED;
            }
        }

        double const final_size = alpha.size();
        LogWeight log_mass = alpha.back();
        if (states > 1) {
            log_mass = log_add(log_mass, alpha[alpha.size() - 2], scale);
        }
""" + source[b:]
    source = source.replace("        double const final_size = alpha.size();\n", "")
    wanted = "            const LogWeight* alpha_row = alpha.data() + t * states;\n"
    assert source.count(wanted) == 1
    source = source.replace(wanted, """            const auto position = static_cast<off_t>(t * states * sizeof(LogWeight));
            if (::fseeko(spool.get(), position, SEEK_SET) != 0 ||
                std::fread(alpha.data(), sizeof(LogWeight), states, spool.get()) != states) {
                return CTC_ALLOCATION_FAILED;
            }
            const LogWeight* alpha_row = alpha.data();
""")
    return source


def fixture():
    import numpy as np
    rng = np.random.default_rng(17)
    frames = tuple(tuple(row) for row in rng.integers(-16,17,(3840,8)).astype("float64")/8)
    labels = tuple(int(y) for y in rng.integers(1,8,401))
    return frames, labels


def child(mode):
    sys.path.insert(0, str(PROJECT))
    from alignlab import train
    from alignlab.data import Sample
    from alignlab.kernel import align

    frames, labels = fixture()
    sample = Sample("resource", frames, labels, 1.75, "audit")
    weights = tuple((0.0, *(float(i == j) for j in range(8))) for i in range(8))
    model = train.Model(weights, ((0.0,) * 9,) * 8)
    headroom = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if mode == "control":
        return {"peak_rss": headroom}

    digests = []
    def capture(logits, labels, vocab):
        result = align(logits, labels, vocab)
        digest = hashlib.sha256()
        digest.update(struct.pack("d", result.loss))
        for matrix in (result.posterior, result.gradient):
            for row in matrix:
                digest.update(struct.pack("8d", *row))
        digests.append(digest.hexdigest())
        return result

    train.align = capture
    times = []
    for _ in range(3):
        start = time.perf_counter()
        updated, report = train.step(model, (sample,))
        times.append(time.perf_counter() - start)
    high_water = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    assert len(set(digests)) == 1 and updated.iteration == 1
    adversarial = []
    for x, ys in (
        (((1e308, -1e308),) * 3, (1,)),
        (((1., -1.), (0., 1.), (1., 0.)), (1,1)),
        (((0., 0.),), ()),
        (((0., 0.),), (1,1)),
    ):
        r = align(x, ys)
        adversarial.append({"loss": r.loss if math.isfinite(r.loss) else "inf",
                            "feasible": r.feasible, "posterior": r.posterior, "gradient": r.gradient})
    return {"peak_rss": high_water, "start_rss": headroom, "samples_seconds": times,
            "median_seconds": statistics.median(times), "output_sha256": digests[0],
            "weighted_training_result": report["loss"], "adversarial": adversarial}


def run():
    source = PROJECT / "native" / "ctc.cpp"
    manifest = json.loads((AUDIT / "manifest.json").read_text())
    assert hashlib.sha256(source.read_bytes()).hexdigest() == manifest["files"]["native/ctc.cpp"]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        alternate = tmp / "spool.cpp"
        alternate.write_text(native_spool(source.read_text()))
        libraries = {}
        for name, candidate in [("dense", source), ("spool", alternate)]:
            library = tmp / f"{name}.dylib"
            subprocess.run(["c++", "-std=c++20", "-O3", "-Wall", "-Wextra", "-Wpedantic",
                            "-Werror", "-fPIC", "-shared", "-I", str(source.parent),
                            str(candidate), "-o", str(library)], check=True)
            libraries[name] = library
        results = {}
        for mode in ("control", "dense", "spool"):
            env = {**os.environ, "ALIGNLAB_CTC_LIB": str(libraries.get(mode,"")),
                   "PYTHONDONTWRITEBYTECODE": "1"}
            p = subprocess.run([sys.executable, __file__, mode], env=env,
                               capture_output=True, text=True, check=True)
            results[mode] = json.loads(p.stdout)
        a, b = results["dense"], results["spool"]
        assert a["output_sha256"] == b["output_sha256"]
        assert a["adversarial"] == b["adversarial"]
        initial = results["control"]["peak_rss"]
        print(json.dumps({"raw": results, "extra_mib": {k: (v["peak_rss"]-initial)/2**20
                                                        for k,v in results.items() if k!="control"},
                          "runtime_contains_all_temporary_io": True}, indent=2))


if __name__ == "__main__":
    if len(sys.argv) == 1:
        run()
    else:
        print(json.dumps(child(sys.argv[1])))
