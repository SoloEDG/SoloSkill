"""Record repeatable baseline workload timings and reference discrepancies."""
import json
from fractions import Fraction
import statistics
import subprocess
import time
import tracemalloc

from feedback.events import EventReader, encode
from feedback.metrics import evaluate
from feedback.replay import Replay
from feedback.training import Model, train_step
from feedback.workload import generate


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


def ranking_workload():
    count, revisions = 1500, 256
    impressions = []
    labels = []
    for index in range(count):
        sample = f"rank-{index}"
        impressions.append({"type": "impression", "id": sample, "entity": "e", "group": "g",
                            "cohort": "c", "time": 1, "seen": 1, "score": (index % 17) / 16,
                            "weight": (1 << 80) + index if index % 47 == 0 else index % 19 + 1})
        labels.append({"type": "label", "id": f"base-{index}", "sample": sample, "time": 2,
                       "seen": 2, "label": index % 2})
    for step in range(revisions):
        index, turn = 34 + step % 64, step // 64
        labels.append({"type": "label", "id": f"revision-{step}", "sample": f"rank-{index}",
                       "time": 2, "seen": 3 + step, "label": (1 - index % 2, None, index % 2,
                                                               1 - index % 2)[turn],
                       "score": ((index + turn + 1) % 17) / 16,
                       "weight": (1 << 100) + 3 * step if step % 7 == 0 else step % 23 + 1})
    return impressions, labels, range(2, 3 + revisions)


def reference_auc(impressions, labels, cutoff):
    """Rebuild from publications, then compare every positive/negative score-bin pair."""
    states = {item["id"]: (item["score"], None, item["weight"]) for item in impressions}
    for event in labels:
        if event["seen"] <= cutoff:
            score, _, weight = states[event["sample"]]
            states[event["sample"]] = event.get("score", score), event["label"], event.get("weight", weight)
    positives, negatives = {}, {}
    for score, label, weight in states.values():
        if label is not None:
            counts = positives if label else negatives
            counts[score] = counts.get(score, 0) + weight
    wins = ties = total = 0
    for pos_score, pos_weight in positives.items():
        for neg_score, neg_weight in negatives.items():
            mass = pos_weight * neg_weight
            total += mass
            if pos_score > neg_score:
                wins += mass
            elif pos_score == neg_score:
                ties += mass
    return float(Fraction(2 * wins + ties, 2 * total)) if total else None


def benchmark_ranking():
    impressions, labels, cutoffs = ranking_workload()
    replay = Replay(impressions + labels)
    reports, stats = measure(lambda: replay.metric_reports(cutoffs))
    assert len(reports) == len(cutoffs)
    for cutoff, report in zip(cutoffs, reports):
        assert report["auc"] == reference_auc(impressions, labels, cutoff), cutoff
    assert stats["median_ns"] <= 100_000_000, stats
    return {**stats, "resident_exposures": len(impressions),
            "distinct_scores": len({event["score"] for event in impressions}),
            "visible_revisions": len(cutoffs) - 1, "exact_reference_matches": len(reports)}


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
    print(json.dumps({"size":count,"seed":16,"event_bytes":len(data),"cutoff":cutoff,
                      "parse":parser,"replay":join,"metrics":quality,"scores":metrics,
                      "training_1":single,"training_7":split,"maximum_weight_difference":weight_error,
                      "maximum_square_difference":square_error,"native_lookup":native,
                      "native_memory_note":"python_traced_peak measures parent only",
                      "ranking_revisions": benchmark_ranking()},indent=2))


if __name__ == "__main__":
    main()
