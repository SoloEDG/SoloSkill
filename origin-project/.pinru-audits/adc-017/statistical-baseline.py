"""Exercise the actual frozen CLI on controlled alignment-report collisions."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def example(name, symbols, labels, strength=42, cohort="field", weight=1):
    frames = tuple((strength, 0) if v == 0 else (0, strength) for v in symbols)
    return {"id": name, "frames": frames, "labels": labels, "weight": weight, "cohort": cohort}


def run_cli(command, rows, model):
    payload = "".join(json.dumps(row) + "\n" for row in rows).encode()
    args = [sys.executable, "-m", "alignlab", command, "--model", str(model), "--chunk", "1"]
    output = subprocess.run(args, input=payload, capture_output=True, check=True, env={
        **os.environ, "PYTHONDONTWRITEBYTECODE": "1",
    })
    return [json.loads(line) for line in output.stdout.splitlines()]


def main():
    slots = {
        "G04": [
            example("clustered", (1,0,0,0,0,1,0,1), (1,1,1)),
            example("distributed", (1,0,0,1,0,0,0,1), (1,1,1)),
            example("blank-only", (0,0,0,0), ()),
            example("no-path", (1,1), (1,1), cohort="cold", weight=2),
        ],
        "G06": [
            {"id": "paired-repeats", "frames": [(0,0)]*7, "labels": [1,1]},
            example("no-path", (1,1), (1,1), cohort="cold"),
        ],
        "F05": [
            example("short-first", (1,0,0,1,1,1), (1,1), weight=3),
            example("short-second", (1,1,1,0,0,1), (1,1), weight=3),
            example("no-path", (1,1), (1,1), cohort="cold", weight=2),
        ],
    }
    with tempfile.TemporaryDirectory() as directory:
        model = Path(directory) / "identity.json"
        model.write_text(json.dumps({
            "format": 1, "iteration": 0,
            "weights": [[0,1,0],[0,0,1]], "velocity": [[0,0,0],[0,0,0]],
        }))
        for slot, rows in slots.items():
            auto_report = run_cli("report", rows, model)
            individual_report = [run_cli("report", (row,), model)[0] for row in rows]
            scores = run_cli("score", rows, model)
            print(json.dumps({
                "slot": slot,
                "inputs": rows,
                "pooled_cli": auto_report[0],
                "individual_cli": individual_report,
                "scores_cli": scores,
            }))


if __name__ == "__main__":
    main()
