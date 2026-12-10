"""Compare the written prompts with each other after binding their exact hashes."""
from difflib import SequenceMatcher
from itertools import combinations
import json
from pathlib import Path
import re

audit = Path(__file__).resolve().parent
doc = json.loads((audit / "prompt-manifest.json").read_text())
prompts = {p["id"]: Path(p["source"]).read_text() for p in doc["tasks"]}
body = {key: re.sub(r"[\W_]+", "", value) for key, value in prompts.items()}
pairs = []
for a, b in combinations(body, 2):
    overlap = SequenceMatcher(None, body[a], body[b], autojunk=False)
    match = overlap.find_longest_match()
    pairs.append({"first": a, "second": b, "equalCodepoints": match.size,
                  "segment": body[a][match.a:match.a + match.size]})
output = {"documentSha256": doc["sha256"], "pairsChecked": len(pairs),
          "method": "longest common normalized substring; semantic review separately",
          "overlaps": sorted(pairs, key=lambda row: -row["equalCodepoints"])}
(audit / "final-dedup.json").write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n")
print(f'{len(pairs)} pairs')
for result in output["overlaps"][:7]:
    print(*result.values(), sep=" ")
