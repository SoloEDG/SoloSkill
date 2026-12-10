"""Probe a deferred path denominator in a fresh copy of the F01 solve."""
import json
from pathlib import Path
import shutil
import tempfile

audit = Path(__file__).resolve().parent
source = Path(json.loads((audit / "p6/feature-01/meta.json").read_text())["workspace"])
work = Path(tempfile.mkdtemp(prefix="adc017-deferred-")) / "work"
shutil.copytree(source, work, ignore=shutil.ignore_patterns("build", "__pycache__"))


def replace(path, old, new):
    file = work / path
    original = file.read_text()
    assert original.count(old) == 1, (path, old)
    file.write_text(original.replace(old, new))


replace("native/ctc.cpp",
        "double* loss, Emit emit, Observe observe) {",
        "double* loss, Emit emit, Observe observe, double loss_correction = 0.0) {")
replace("native/ctc.cpp",
        "*loss = std::max(0.0, -natural_log(log_mass, scale));",
        """const LogWeight normalization{-std::scalbn(loss_correction, -scale)};
    *loss = std::max(0.0, -natural_log(log_mass + normalization, scale));""")
for suffix in ("cpp", "h"):
    replace("native/ctc." + suffix,
            "ctc_path_emit emit, ctc_path_observe observe, double* loss)",
            "ctc_path_emit emit, ctc_path_observe observe, double loss_correction, double* loss)")
replace("native/ctc.cpp", "loss, apply, collect);", "loss, apply, collect, loss_correction);")
replace("alignlab/symbols.py", "def run_path(frames, vocab, labels, emit, observe):",
        "def run_path(frames, vocab, labels, emit, observe, loss_correction=0.0):")
replace("alignlab/symbols.py", "Size, Emit, Observe, DP)(", "Size, Emit, Observe, Double, DP)(")
replace("alignlab/symbols.py", "Observe(wrap(observe)), ct.byref(loss))",
        "Observe(wrap(observe)), loss_correction, ct.byref(loss))")
replace("alignlab/symbol_train.py", "from pathlib import Path", "import os\nfrom pathlib import Path")
replace("alignlab/symbol_train.py",
        "self.scores.row(frame), self.peaks[frame], self.log_masses[frame], self.scores.scale,",
        """self.scores.row(frame), self.peaks[frame],
            0.0 if os.getenv("ADC017_PER_PATH_DENOMINATOR") == "deferred" else self.log_masses[frame],
            self.scores.scale,""")
replace("alignlab/symbol_train.py",
        "feasible, loss = run_path(frames, self.vocab, labels, emit, observe)",
        """correction = math.fsum(log_masses) if os.getenv("ADC017_PER_PATH_DENOMINATOR") == "deferred" else 0.0
        feasible, loss = run_path(frames, self.vocab, labels, emit, observe, correction)""")
replace("tests/test_symbol_train.py",
        "((1e308, -1e308, -1e308), (1,), 3)]:",
        """((1e308, -1e308, -1e308), (1,), 3),
                                       ((8e307, -8e307, 8e307), (1,), 3),
                                       ((1e308, -1e308, 1e308), (1,), 3),
                                       ((1e308, 1e308, 1e308), (1, 1), 5)]:""")
replace("tests/test_kernel.py", "import math", "import math\nimport os")
replace("tests/test_kernel.py", "feasible, loss = run_path(4, 3, sample.labels, emit, observe)",
        """correction = math.fsum(log_masses) if os.getenv("ADC017_PER_PATH_DENOMINATOR") == "deferred" else 0.0
        feasible, loss = run_path(4, 3, sample.labels, emit, observe, correction)""")
print(work)
