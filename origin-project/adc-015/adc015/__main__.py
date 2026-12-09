import argparse
import json
from pathlib import Path
from dataclasses import asdict
from .diagnose import compare
from .evidence import report, verify_correction
from .snapshots import Snapshot, samples


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--node")
    parser.add_argument("--window")
    parser.add_argument("--evidence", action="store_true")
    parser.add_argument("--candidate", type=Path,
                        help="JSON file with evidence, reason and replacement snapshots")
    args = parser.parse_args()
    rows = samples()
    if args.candidate:
        candidate = json.loads(args.candidate.read_text())
        if not candidate.get("evidence") or not candidate.get("reason"):
            parser.error("candidate must include evidence and reason")
        replacements = tuple(Snapshot(**row) for row in candidate["replacements"])
        result = {"evidence": candidate["evidence"], "reason": candidate["reason"],
                  "verification": verify_correction(rows, replacements)}
    elif args.evidence:
        result = report(rows, args.node, args.window)
    else:
        result = asdict(compare(rows, args.node, args.window)[0])
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
