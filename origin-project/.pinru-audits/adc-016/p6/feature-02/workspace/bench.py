"""Record repeatable baseline workload timings and reference discrepancies."""
from dataclasses import replace
import json
import statistics
import subprocess
import time
import tracemalloc

from feedback.events import EventReader, encode
from feedback.metrics import evaluate
from feedback.replay import Replay
from feedback.training import Model, predict, train_step, vector
from feedback.workload import example, generate


def measure(run, repeats=7):
    run()
    samples = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        result = run()
        samples.append(time.perf_counter_ns()-start)
    tracemalloc.start()
    try:
        run()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return result, {"median_ns":int(statistics.median(samples)),"samples_ns":samples,
                    "python_traced_peak":peak}


def sparse_training():
    count, steps, decay = 65_536, 20, 0.01
    template = Replay(example()).rows(20)[0]
    by_coordinate = {}
    index = 0
    while len(by_coordinate) < 252:
        row = replace(template, entity=f"sparse-{index}", sample=f"sparse-{index}", label=index % 2)
        by_coordinate[max(vector(row))] = row
        index += 1
    rows = list(by_coordinate.values())
    batches = [rows[:126], rows[126:]]
    maximum_touched = max(len({key for row in batch for key in vector(row)}) for batch in batches)
    assert maximum_touched == 128
    weights = {key: (key % 31 + 1) / 100 for key in range(2, count + 2)}
    intervals = [(2, 6), (4, 9), (13, 16)]
    freezes = {key: intervals for key in weights if key % 64 == 0}
    freezes.update({key: intervals for key in list(by_coordinate)[::3]})

    def fit():
        model = Model(weights, freeze_intervals=freezes, decay=decay)
        for step in range(steps):
            batch = batches[step % len(batches)]
            train_step(model, batch, workers=3)
            predict(model, batch[0])
        return model

    model, timings = measure(fit)
    assert model.step == steps and len(model.weights) == count + 2
    assert len(model.accumulation) == len(by_coordinate) + 2
    for key in weights.keys() - by_coordinate.keys():
        expected = weights[key]
        for step in range(1, steps + 1):
            if not any(start <= step < stop for start, stop in freezes.get(key, ())):
                expected *= 1 - decay
        assert model.weights[key] == expected
    budget_ns = 45_000_000
    assert timings["median_ns"] <= budget_ns, timings
    return {"registered_weights":count,"steps":steps,"maximum_touched":maximum_touched,
            "budget_ns":budget_ns,**timings}


def main():
    sparse = sparse_training()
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
    print(json.dumps({"size":count,"seed":16,"event_bytes":len(data),"cutoff":cutoff,
                      "parse":parser,"replay":join,"metrics":quality,"scores":metrics,
                      "training_1":single,"training_7":split,"maximum_weight_difference":weight_error,
                      "maximum_square_difference":square_error,"native_lookup":native,
                      "sparse_training":sparse,
                      "native_memory_note":"python_traced_peak measures parent only"},indent=2))


if __name__ == "__main__":
    main()
