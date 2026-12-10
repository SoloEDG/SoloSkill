import json
import sys

rows = [json.loads(line) for line in sys.stdin]
entities = {entity: i for i, entity in enumerate(sorted({r["entity"] for r in rows}))}
for row in rows:
    if row["label_time"] is not None:
        print(entities[row["entity"]], int(row["cohort"] == "west"), row["time"],
              row["label_time"], round(row["score"]*100))
