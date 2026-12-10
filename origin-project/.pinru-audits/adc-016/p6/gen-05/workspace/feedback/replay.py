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


@dataclass(frozen=True)
class WindowObservation:
    """Elapsed time to first positive or inclusive end of known follow-up; -1 if unknown."""
    cohort: str
    score: float
    elapsed: int
    positive: bool


class Replay:
    def __init__(self, events):
        known = {}
        self.features = defaultdict(list)
        self.impressions = []
        self.labels = defaultdict(list)
        self.followups = defaultdict(list)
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
            elif kind == "label":
                self.labels[event["sample"]].append(event)
            else:
                self.followups[event["sample"]].append(event)
        self.impressions.sort(key=lambda e: (e["time"], e["id"]))
        for series in self.features.values():
            series.sort(key=lambda e: (e["effective"], e["seen"], e["id"]))
        for series in self.labels.values():
            series.sort(key=lambda e: (e["seen"], e["id"]))

    def rows(self, cutoff):
        return list(self.iter_rows(cutoff))

    def window_observations(self, cutoff):
        for item in self.impressions:
            if item["seen"] > cutoff:
                continue
            sample, origin = item["id"], item["time"]
            positive = stopped = None
            complete = -1
            for event in self.followups.get(sample, ()):
                if event["seen"] > cutoff:
                    continue
                age = event["time"] - origin
                if age < 0:
                    raise ValueError(f"followup predates impression {sample!r}")
                if event["status"] == "positive":
                    if positive is not None and positive != age:
                        raise ValueError(f"conflicting first positives for {sample!r}")
                    positive = age
                elif event["status"] == "censored":
                    if stopped is not None and stopped != age:
                        raise ValueError(f"conflicting tracking ends for {sample!r}")
                    stopped = age
                else:
                    complete = max(complete, age)
            if ((positive is not None and complete >= positive) or
                    (stopped is not None and complete > stopped) or
                    (positive is not None and stopped is not None and positive > stopped)):
                raise ValueError(f"inconsistent followup for {sample!r}")
            end = stopped if stopped is not None else complete
            if positive is not None:
                end = positive
            yield WindowObservation(item["cohort"], item["score"], end, positive is not None)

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
            label = next((event for event in reversed(self.labels.get(item["id"], ()))
                          if event["seen"] <= cutoff and event["time"] >= item["time"]), None)
            yield Row(item["id"], item["entity"], item["time"], item["group"], item["cohort"],
                      item["score"], feature, label["label"] if label else None,
                      label["time"] if label else None)
