"""Record repeatable baseline workload timings and reference discrepancies."""
import json
import random
import statistics
import subprocess
import time
import tracemalloc

from feedback.events import EventReader, encode
from feedback.metrics import evaluate
from feedback.replay import Replay
from feedback.training import Model, train_step
from feedback.workload import generate


def measure(run, repeats=7, verify=None):
    warmup = run()
    if verify is not None:
        verify(warmup)
    samples = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        result = run()
        samples.append(time.perf_counter_ns()-start)
        if verify is not None:
            verify(result)
    tracemalloc.start()
    try:
        memory_result = run()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    if verify is not None:
        verify(memory_result)
    return result, {"median_ns":int(statistics.median(samples)),"samples_ns":samples,
                    "python_traced_peak":peak}


def measure_native_asof(versions, requests, expected):
    records = (" ".join(map(str, record)) for batch in (versions, requests) for record in batch)
    wire = "\n".join([f"{len(versions)} {len(requests)}", *records]) + "\n"

    def run():
        return subprocess.run(["build/feedback-native", "lookup-asof"], input=wire,
                              capture_output=True, text=True, check=True).stdout.splitlines()

    def verify(results):
        assert results == expected, "native historical association disagrees with its reference"

    return measure(run, verify=verify)[1]


def historical_batch():
    rng = random.Random(16)
    versions = []
    requests = []
    for index in range(3000):
        entity = 0 if index < 2000 else 1 + (index - 2000) % 50
        effective = 1000 + index // 4 if entity == 0 else rng.randrange(1000, 1500)
        delay = 200 if index % 4 == 3 else rng.randrange(201)
        versions.append((entity, effective, effective + delay, index))

        effective = rng.randrange(950, 1550)
        if index >= 2000:
            entity = rng.randrange(1, 51) if index < 2200 else rng.randrange(51, 251)
        requests.append((entity, effective, effective + rng.randrange(-220, 221)))
    rng.shuffle(versions)
    rng.shuffle(requests)

    expected = []
    hot_hits = cold_hits = 0
    for entity, effective, cutoff in requests:
        winner = max(((start, seen, version) for owner, start, seen, version in versions
                      if owner == entity and start <= effective and seen <= cutoff), default=None)
        expected.append(str(winner[2]) if winner is not None else "-")
        hot_hits += winner is not None and entity == 0
        cold_hits += winner is not None and entity != 0
    assert 0 < hot_hits < 2000 and 0 < cold_hits <= 200
    timing = measure_native_asof(versions, requests, expected)
    assert timing["median_ns"] < 100_000_000, f"historical batch exceeded 100 ms: {timing}"
    return {"versions": len(versions), "requests": len(requests), "hot_versions": 2000,
            "hot_requests": 2000, "max_publication_delay": 200, "hot_hits": hot_hits,
            "cold_hits": cold_hits, "matches_exhaustive": True, **timing}


def main():
    count = 8000
    events = list(generate(count))
    data = encode(events)
    cutoff = count+100

    def parse():
        reader = EventReader()
        parsed = [row for offset in range(0,len(data),4096)
                  for row in reader.feed(data[offset:offset+4096])]
        reader.finish()
        return parsed

    parsed, parser = measure(parse)
    assert parsed == events

    replay = Replay(parsed)
    rows, join = measure(lambda: replay.rows(cutoff))
    expected_scores = [row.score for row in rows]
    metrics, quality = measure(lambda: evaluate(rows, expected_scores))

    def fit(workers):
        model = Model()
        for _ in range(3):
            train_step(model,rows,workers)
        return model

    reference, single = measure(lambda:fit(1))
    sharded, split = measure(lambda:fit(7))
    weight_error = max(abs(sharded.weights[k]-v) for k,v in reference.weights.items())
    square_error = max(abs(sharded.accumulation[k]-v) for k,v in reference.accumulation.items())
    assert weight_error < 1e-12 and square_error < 1e-12

    history = [event for event in events if event["type"] == "feature"]
    impressions = [event for event in events if event["type"] == "impression" and event["seen"] <= cutoff]
    entities = sorted({event["entity"] for event in history + impressions})
    entity_ids = {name: idx for idx, name in enumerate(entities)}
    version_ids = {name: idx for idx, name in enumerate(sorted(event["id"] for event in history))}
    versions = [(entity_ids[event["entity"]], event["effective"], event["seen"], version_ids[event["id"]])
                for event in history]
    requests = [(entity_ids[event["entity"]], event["time"], event["seen"]) for event in impressions]
    expected = [str(version_ids[row.feature.event]) if row.feature else "-" for row in rows]
    native = measure_native_asof(versions, requests, expected)
    print(json.dumps({"size":count,"seed":16,"event_bytes":len(data),"cutoff":cutoff,
                      "parse":parser,"replay":join,"metrics":quality,"scores":metrics,
                      "training_1":single,"training_7":split,"maximum_weight_difference":weight_error,
                      "maximum_square_difference":square_error,"native_lookup_asof":native,
                      "historical_batch":historical_batch(),
                      "native_memory_note":"python_traced_peak measures parent only"},indent=2))


if __name__ == "__main__":
    main()
