"""Command line interface for byte replay and measurements."""
import argparse
from dataclasses import asdict
import json
import sys

from .events import EventReader, encode, finite_constant, finite_float, unique_keys
from .metrics import DEFAULT_BIN_EDGES, compare_calibration, evaluate
from .replay import Replay
from .training import Model, predict, train_step
from .workload import example, generate


def read_replay(stream, chunk_size):
    reader = EventReader()
    chunks = iter(lambda: stream.read(chunk_size), b"")
    replay = Replay(event for chunk in chunks for event in reader.feed(chunk))
    reader.finish()
    return replay


def read_json_arg(text):
    return json.loads(text, object_pairs_hook=unique_keys,
                      parse_constant=finite_constant, parse_float=finite_float)


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("fixture", help="write deterministic event bytes")
    make.add_argument("--size", type=int)
    for name in ("replay", "train", "metrics"):
        command = commands.add_parser(name)
        command.add_argument("--cutoff", type=int, default=20)
        command.add_argument("--chunk", type=int, default=8192)
    train = commands.choices["train"]
    train.add_argument("--workers", type=int, default=1)
    train.add_argument("--parallel", action="store_true")
    train.add_argument("--steps", type=int, default=1)
    calibration = commands.add_parser("calibration", help="compare two periods at a fixed cohort mix")
    calibration.add_argument("first", help="first period NDJSON file")
    calibration.add_argument("second", help="second period NDJSON file")
    calibration.add_argument("--first-cutoff", type=int, required=True)
    calibration.add_argument("--second-cutoff", type=int, required=True)
    calibration.add_argument("--target-weights", type=read_json_arg, required=True, help="JSON object of cohort weights")
    calibration.add_argument("--bin-edges", type=read_json_arg, default=DEFAULT_BIN_EDGES, help="JSON array of bin edges")
    calibration.add_argument("--chunk", type=int, default=8192)
    args = parser.parse_args()
    if args.command == "fixture":
        events = example() if args.size is None else generate(args.size)
        for event in events:
            sys.stdout.buffer.write(encode([event]))
        return
    if args.chunk < 1:
        parser.error("--chunk must be positive")
    try:
        if args.command == "calibration":
            with open(args.first, "rb") as first_file:
                first = read_replay(first_file, args.chunk)
            with open(args.second, "rb") as second_file:
                second = read_replay(second_file, args.chunk)
            print(json.dumps(compare_calibration(
                (first.iter_rows(args.first_cutoff),), (second.iter_rows(args.second_cutoff),),
                args.target_weights, bin_edges=args.bin_edges), ensure_ascii=False, allow_nan=False))
            return
        replay = read_replay(sys.stdin.buffer, args.chunk)
        rows = replay.rows(args.cutoff)
        if args.command == "replay":
            for row in rows:
                print(json.dumps(asdict(row), ensure_ascii=False, allow_nan=False))
        elif args.command == "metrics":
            print(json.dumps(evaluate(rows, [row.score for row in rows])))
        else:
            model = Model()
            history = [train_step(model, rows, args.workers, parallel=args.parallel)
                       for _ in range(args.steps)]
            scores = [predict(model,row) for row in rows]
            print(json.dumps({"history":history,"weights":model.weights,
                              "squares":model.accumulation,
                              "evaluation":evaluate(rows,scores)}, allow_nan=False))
    except (ValueError, OSError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
