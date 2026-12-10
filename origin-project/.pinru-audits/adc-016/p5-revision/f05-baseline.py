import itertools
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[3] / "adc-016"
sys.path.insert(0, str(root))
from feedback.events import encode
from feedback.metrics import evaluate
from feedback.replay import Replay
from feedback.training import Model, train_step


def impression(name, time, side):
    return dict(type="impression", id=name, entity="E", time=time, seen=time,
                group=side, cohort="c", score=0.5)


def label(name, sample, time, seen):
    return dict(type="label", id=name, sample=sample, time=time, seen=seen, label=1)


def command(args, data):
    return subprocess.check_output(args, cwd=root, input=data)


events = [
    impression("long-train", 0, "train"),
    label("long-original", "long-train", 16, 16),
    impression("late-train", 11, "train"),
    label("late", "late-train", 12, 12),
    impression("short-held", 2, "held"),
    label("short", "short-held", 4, 4),
    impression("edge-held", 20, "held"),
    label("edge", "edge-held", 22, 22),
    impression("missing-held", 7, "held"),
    label("long-revised", "long-train", 20, 29),
]
scores = dict(zip((e["id"] for e in events if e["type"] == "impression"),
                  [100, 90, 95, 97, 101]))
for cutoff in [23, 30]:
    current = [
        json.loads(line)
        for line in command([sys.executable, "-m", "feedback", "replay", "--cutoff", str(cutoff)],
                            encode(events)).splitlines()
    ]
    candidates = [r for r in current if r["label_time"] is not None]
    native_input = [f"{len(candidates)} 2"] + [
        f"{i} {scores[r['sample']]}" for i, r in enumerate(candidates)
    ]
    result = command(["build/feedback-native", "rank"], ("\n".join(native_input) + "\n").encode())
    ordinary = [candidates[int(i)]["sample"] for i in result.splitlines()]
    eligible = []
    for i, j in itertools.combinations(range(len(candidates)), 2):
        a, b = candidates[i], candidates[j]
        if a["group"] == b["group"]:
            continue
        if a["entity"] == b["entity"] and a["time"] <= b["label_time"] and b["time"] <= a["label_time"]:
            continue
        eligible.append((-(scores[a["sample"]]+scores[b["sample"]]), i, j))
    score, i, j = min(eligible)
    expected = [candidates[ix]["sample"] for ix in [i, j]]
    materialized = {row.sample: row for row in Replay(events).rows(cutoff)}
    train_rows = [materialized[s] for s in expected if materialized[s].group == "train"]
    eval_rows = [materialized[s] for s in expected if materialized[s].group == "held"]
    training = train_step(Model(), train_rows, 1)
    scores_checked = evaluate(eval_rows,[row.score for row in eval_rows])
    assert training["samples"] == [row.sample for row in train_rows]
    assert scores_checked["labelled"] == len(eval_rows)
    print(json.dumps({
        "cutoff": cutoff,
        "replay": [(r["sample"], r["time"], r["label_time"], r["group"]) for r in current],
        "native_rank": ordinary,
        "oracle": expected,
        "oracle_score": -score,
        "verified_train_samples": training["samples"],
        "verified_held_samples": [row.sample for row in eval_rows],
    }))
    assert ordinary == ["long-train", "edge-held"]
    assert expected == (["long-train", "edge-held"] if cutoff == 23 else ["late-train", "edge-held"])
