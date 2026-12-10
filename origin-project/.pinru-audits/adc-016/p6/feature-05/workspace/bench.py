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
    result = run()
    if verify is not None:
        verify(result)
    samples = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        result = run()
        samples.append(time.perf_counter_ns()-start)
        if verify is not None:
            verify(result)
    tracemalloc.start()
    try:
        run()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return result, {"median_ns":int(statistics.median(samples)),"samples_ns":samples,
                    "python_traced_peak":peak}


def reference_window_median(revisions, query, cutoff):
    entity, excluded, left, right = query
    final = {}
    for owner, group, effective, seen, revision, value in revisions:
        if owner != entity or group == excluded or not left < effective <= right or seen > cutoff:
            continue
        identity = (group, effective)
        prior = final.get(identity)
        if prior is None or (seen, revision) > prior[:2]:
            final[identity] = (seen, revision, value)
    values = sorted(value for _, _, value in final.values() if value is not None)
    return None if not values else values[(len(values)-1)//2]


def bench_window_median():
    rng = random.Random(16)
    cutoff = 40000
    entity = 42
    revisions = [(entity, 1, 30000, 30000, 0, 17), (entity, 1, 30000, cutoff, 1, None)]
    base = [(entity, rng.randrange(12), 1+4*index, 1+4*index, index+2, rng.randint(-800, 800))
            for index in range(4498)]
    revisions.extend(base)
    for revision in range(4500, 7000):
        _, group, effective, _, _, _ = rng.choice(base)
        seen = cutoff+1 if revision % 7 == 0 else effective+rng.randrange(20)
        value = None if revision % 4 == 0 else rng.randint(-800, 800)
        revisions.append((entity, group, effective, seen, revision, value))
    rng.shuffle(revisions)

    empty_after_retraction = (entity, 0, 29000, 30000)
    queries = [empty_after_retraction] * 2
    for index in range(5998):
        right = rng.randrange(1, 22000)
        width = rng.randint(1, 200) if index % 3 == 0 else rng.randint(9000, 22000)
        queries.append((entity, rng.randrange(14), max(0, right-width), right))
    rng.shuffle(queries)
    assert reference_window_median(revisions, empty_after_retraction, cutoff-1) == 17
    assert reference_window_median(revisions, empty_after_retraction, cutoff) is None
    expected = [reference_window_median(revisions, query, cutoff) for query in queries]

    records = [f"{owner} {group} {effective} {seen} {revision} {'-' if value is None else value}"
               for owner, group, effective, seen, revision, value in revisions]
    requests = [f"{owner} {group} {left} {right}" for owner, group, left, right in queries]
    wire = "\n".join([f"{len(records)} {len(requests)} {cutoff}", *records, *requests])+"\n"

    def run():
        return subprocess.run(["build/feedback-native", "window-median"], input=wire,
                              text=True, capture_output=True, check=True).stdout

    def verify(output):
        actual = [None if value == "-" else float(value) for value in output.splitlines()]
        assert len(actual) == len(expected), (len(actual), len(expected))
        for index, (received, wanted) in enumerate(zip(actual, expected)):
            assert received == wanted, (index, queries[index], received, wanted)

    _, timing = measure(run, verify=verify)
    assert timing["median_ns"] <= 400_000_000, timing
    return {**timing, "revisions": len(revisions), "queries": len(queries), "entities": 1,
            "mismatches": 0, "budget_ns": 400_000_000}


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

    history = [e for e in events if e["type"]=="feature" and e["seen"] <= cutoff]
    impressions = [e for e in events if e["type"]=="impression" and e["seen"] <= cutoff]
    entity_ids = {name:i for i,name in enumerate(sorted({e["entity"] for e in impressions}))}
    version_ids = {e["id"]:i for i,e in enumerate(sorted(history,key=lambda x:x["id"]))}
    versions = [f'{entity_ids[e["entity"]]} {e["effective"]} {e["seen"]} {version_ids[e["id"]]}' for e in history]
    requests = [f'{entity_ids[e["entity"]]} {e["time"]}' for e in impressions]
    wire = "\n".join([f"{len(versions)} {len(requests)}",*versions,*requests])+"\n"

    def native_lookup():
        return subprocess.run(["build/feedback-native","lookup"], input=wire, capture_output=True,
                              text=True, check=True).stdout.splitlines()

    results, native = measure(native_lookup)
    assert results == [str(version_ids[r.feature.event]) if r.feature else "-" for r in rows]
    window = bench_window_median()
    print(json.dumps({"size":count,"seed":16,"event_bytes":len(data),"cutoff":cutoff,
                      "parse":parser,"replay":join,"metrics":quality,"scores":metrics,
                      "training_1":single,"training_7":split,"maximum_weight_difference":weight_error,
                      "maximum_square_difference":square_error,"native_lookup":native,
                      "native_window_median":window,
                      "native_memory_note":"python_traced_peak measures parent only"},indent=2))


if __name__ == "__main__":
    main()
