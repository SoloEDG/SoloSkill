"""Verify and time the native sample command, including process startup and I/O."""
import json
import random
import statistics
import subprocess
import time
from fractions import Fraction


def workload(extreme):
    randomizer = random.Random(16)
    rows = []
    weights = {}
    positives = (7, 211, 20001)
    for identity in range(20000):
        if identity % 251 == 0:
            weight = "1.7976931348623157e308" if extreme else "1e12"
        elif identity % 10 == 0:
            weight = "4.9406564584124654e-324" if extreme else "1e-12"
        else:
            weight = str(randomizer.randint(1, 1000) / 32)
        available = int(identity % 137 != 0)
        rows.append(f"{identity} {weight} {available}\n")
        if available and identity not in positives:
            weights[identity] = Fraction(float(weight))
    randomizer.shuffle(rows)
    limit = 256
    header = f"{len(rows)} {limit} 24680 16 {len(positives)}\n{' '.join(map(str, positives))}\n"
    return (header + "".join(rows)).encode(), weights, limit


def run(wire):
    return subprocess.run(["build/feedback-native", "sample"], input=wire,
                          check=True, capture_output=True, timeout=10).stdout.splitlines()


def benchmark(extreme):
    wire, weights, limit = workload(extreme)
    reference = run(wire)
    if len(reference) != limit:
        raise AssertionError(f"expected {limit} samples, got {len(reference)}")
    total = sum(weights.values())
    max_relative_error = 0.0
    for line in reference:
        identity, reported = line.split()
        weight = weights.pop(int(identity))
        expected = weight / total
        relative_error = float(abs(Fraction(reported.decode()) / expected - 1))
        if relative_error > 1e-14:
            raise AssertionError(f"incorrect probability for {identity}: {reported} != {float(expected)}")
        max_relative_error = max(max_relative_error, relative_error)
        total -= weight

    samples = []
    for _ in range(11):
        start = time.perf_counter_ns()
        result = run(wire)
        samples.append((time.perf_counter_ns() - start) / 1e6)
        if result != reference:
            raise AssertionError("sampling output varied across repeated requests")
    return {"input_rows": 20000, "draws": limit, "input_bytes": len(wire),
            "median_ms": statistics.median(samples), "samples_ms": samples,
            "max_probability_relative_error": max_relative_error}


if __name__ == "__main__":
    reports = {"hotspot_and_rare": benchmark(False), "binary64_extremes": benchmark(True)}
    print(json.dumps(reports, indent=2))
    if any(report["median_ms"] > 55 for report in reports.values()):
        raise SystemExit("sample median exceeded 55 ms")
