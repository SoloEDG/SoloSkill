"""Visible sample membership, chronological lookup, and label assembly."""
from bisect import bisect_right
from collections import defaultdict
import json
from dataclasses import dataclass
from typing import Optional

from .events import validate
from .metrics import Scorecard


@dataclass(frozen=True)
class Feature:
    event: str
    effective: int
    seen: int
    value: float


@dataclass(frozen=True)
class Row:
    sample: str
    entity: str
    time: int
    group: str
    cohort: str
    score: float
    feature: Optional[Feature]
    label: Optional[int]
    label_time: Optional[int]
    weight: float = 1


class Replay:
    def __init__(self, events):
        known = {}
        self.features = defaultdict(list)
        self.impressions = []
        self.labels = defaultdict(list)
        for event in events:
            validate(event)
            event_id = event["id"]
            signature = json.dumps(event, sort_keys=True, allow_nan=False)
            if event_id in known:
                if signature != known[event_id]:
                    raise ValueError(f"conflicting event id {event_id!r}")
                continue
            event = dict(event)
            known[event_id] = signature
            kind = event["type"]
            if kind == "feature":
                self.features[event["entity"]].append(event)
            elif kind == "impression":
                self.impressions.append(event)
            else:
                self.labels[event["sample"]].append(event)
        self.impressions.sort(key=lambda e: (e["time"], e["id"]))
        for series in self.features.values():
            series.sort(key=lambda e: (e["effective"], e["seen"], e["id"]))
        for series in self.labels.values():
            series.sort(key=lambda e: (e["seen"], e["id"]))

    def rows(self, cutoff):
        return list(self.iter_rows(cutoff))

    def _versions(self, item, cutoff):
        """Yield complete row states at distinct observation times for one exposure."""
        seen = item["seen"]
        score, label, weight = item["score"], None, item.get("weight", 1)
        label_time = None
        for event in self.labels.get(item["id"], ()):
            if event["seen"] > cutoff:
                break
            if event["time"] < item["time"]:
                continue
            next_seen = max(seen, event["seen"])
            if next_seen != seen:
                yield seen, (score, label, weight), label_time
            seen = next_seen
            score = event.get("score", score)
            weight = event.get("weight", weight)
            label = event["label"]
            label_time = event["time"] if label is not None else None
        yield seen, (score, label, weight), label_time

    def metric_reports(self, cutoffs):
        """Evaluate all requested observation cutoffs in one sweep, returning input order."""
        cutoffs = list(cutoffs)
        if not cutoffs:
            return []
        ordered = sorted(set(cutoffs))
        first, last = ordered[0], ordered[-1]
        card = Scorecard()
        changes = []
        for item in self.impressions:
            if item["seen"] > last:
                continue
            initial = previous = None
            for seen, state, _ in self._versions(item, last):
                if seen <= first:
                    initial = state
                elif state != previous:
                    changes.append((seen, previous, state))
                previous = state
            if initial is not None:
                card.update(*initial, 1)
        changes.sort(key=lambda change: change[0])
        index = 0
        reports = {}
        for cutoff in ordered:
            while index < len(changes) and changes[index][0] <= cutoff:
                _, previous, state = changes[index]
                if previous is not None:
                    card.update(*previous, -1)
                card.update(*state, 1)
                index += 1
            reports[cutoff] = card.report()
        return [reports[cutoff].copy() for cutoff in cutoffs]

    def iter_rows(self, cutoff):
        features = {}
        for entity, history in self.features.items():
            visible = [event for event in history if event["seen"] <= cutoff]
            features[entity] = ([event["effective"] for event in visible], visible)
        for item in self.impressions:
            if item["seen"] > cutoff:
                continue
            times, history = features.get(item["entity"], ((), ()))
            index = bisect_right(times, item["time"]) - 1
            feature = None
            if index >= 0:
                event = history[index]
                feature = Feature(event["id"], event["effective"], event["seen"], event["value"])
            for _, (score, label, weight), label_time in self._versions(item, cutoff):
                pass
            yield Row(item["id"], item["entity"], item["time"], item["group"], item["cohort"],
                      score, feature, label, label_time, weight)
