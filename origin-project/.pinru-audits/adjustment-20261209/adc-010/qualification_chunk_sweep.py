"""Second causal probe: does chunk size change the memory/latency frontier?"""
import hashlib
import json
import platform
import sys
from pathlib import Path

from qualification_probe import PROJECT, engine, np, stream_grouped, timed


results = []
for n, d, distribution in [(1024, 32, 'balanced'), (4096, 32, 'hot'), (4096, 32, 'balanced')]:
    f = engine.make_fixture(n, d, 4, 19, distribution)
    capacity = n // 4
    reference = engine.execute(f, capacity, 'grouped')
    for chunk in (8, 16, 64, 256, 1024):
        assignment, output = stream_grouped(f, capacity, chunk)
        assert np.array_equal(reference['assignments'], assignment)
        error = float(np.max(np.abs(reference['output'] - output)))
        assert error < 5e-15
        results.append({'tokens': n, 'width': d, 'distribution': distribution,
                        'chunk_size': chunk, 'max_abs_error': error,
                        'measurements': timed(lambda: stream_grouped(f, capacity, chunk))})
report = {'project': 'adc-010', 'round': 2, 'hypothesis': 'grouping within bounded chunks can reduce full-buffer memory while retaining throughput; chunk size may shift the frontier',
          'environment': {'platform': platform.platform(), 'python': sys.version.split()[0], 'numpy': np.__version__},
          'source_sha256': hashlib.sha256((PROJECT / 'native/engine.py').read_bytes()).hexdigest(),
          'probe_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'scope': 'input preallocated, full output retained for result equality, two warmups + five wall samples, tracemalloc one separate execution',
          'results': results}
print(json.dumps(report, indent=2, allow_nan=False))
