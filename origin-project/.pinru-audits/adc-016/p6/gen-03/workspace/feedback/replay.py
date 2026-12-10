"""Visible sample membership, chronological lookup, and label assembly."""
from bisect import bisect_right
from collections import defaultdict
import json
from dataclasses import dataclass
from typing import Optional

from .events import validate


@dataclass(frozen=True)
class Feature:
    event: str
    effective: int
    seen: int
    value: float


class _FeatureHistory:
    """Find the rightmost eligible version using subtree publication minima."""

    def __init__(self, events):
        events.sort(key=lambda event: (event["effective"], event["seen"], event["id"]))
        self.versions = [Feature(event["id"], event["effective"], event["seen"], event["value"])
                         for event in events]
        self.times = [version.effective for version in self.versions]
        self.leaves = 1 << (len(events) - 1).bit_length()
        self.min_seen = [float("inf")] * (2 * self.leaves)
        for idx, version in enumerate(self.versions, self.leaves):
            self.min_seen[idx] = version.seen
        for node in range(self.leaves - 1, 0, -1):
            self.min_seen[node] = min(self.min_seen[2 * node], self.min_seen[2 * node + 1])

    def find(self, effective, cutoff):
        end = bisect_right(self.times, effective)
        return self._rightmost_visible(1, 0, self.leaves, end, cutoff)

    def _rightmost_visible(self, node, first, last, end, cutoff):
        if first >= end or self.min_seen[node] > cutoff:
            return None
        if last - first == 1:
            return self.versions[first]
        middle = (first + last) // 2
        return (self._rightmost_visible(2 * node + 1, middle, last, end, cutoff)
                or self._rightmost_visible(2 * node, first, middle, end, cutoff))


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


class Replay:
    def __init__(self, events):
        known = {}
        features = defaultdict(list)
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
                features[event["entity"]].append(event)
            elif kind == "impression":
                self.impressions.append(event)
            else:
                self.labels[event["sample"]].append(event)
        self.impressions.sort(key=lambda e: (e["time"], e["id"]))
        self.features = {entity: _FeatureHistory(series) for entity, series in features.items()}
        for series in self.labels.values():
            series.sort(key=lambda e: (e["seen"], e["id"]))

    def rows(self, cutoff):
        return list(self.iter_rows(cutoff))

    def iter_rows(self, cutoff):
        for item in self.impressions:
            if item["seen"] > cutoff:
                continue
            history = self.features.get(item["entity"])
            feature = history.find(item["time"], item["seen"]) if history is not None else None
            label = next((event for event in reversed(self.labels.get(item["id"], ()))
                          if event["seen"] <= cutoff and event["time"] >= item["time"]), None)
            yield Row(item["id"], item["entity"], item["time"], item["group"], item["cohort"],
                      item["score"], feature, label["label"] if label else None,
                      label["time"] if label else None)
