"""Strict NDJSON framing, schema validation, and replay projection."""
import json
import math

from ._projected_json import ProjectedJSON, finite_constant, finite_float, object_digest, value_digest


_REQUIRED = {
    "feature": ("id", "entity", "effective", "seen", "value"),
    "impression": ("id", "entity", "time", "seen", "cohort", "group", "score"),
    "label": ("id", "sample", "time", "seen", "label"),
}
_PROJECTED = {kind: frozenset(("type", *fields)) for kind, fields in _REQUIRED.items()}
_INTEGER_FIELDS = {"effective", "seen", "time", "label"}
_NUMBER_FIELDS = {"value", "score"}
_STRING_FIELDS = set().union(*_PROJECTED.values()) - _INTEGER_FIELDS - _NUMBER_FIELDS


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key!r}")
        result[key] = value
    return result


class _ProjectedEvent(dict):
    __slots__ = ("extras",)

    def __init__(self, event, extras):
        super().__init__(event)
        self.extras = extras


def _split_event(event):
    fields = _PROJECTED[event["type"]]
    if len(event) == len(fields):
        return event, None
    selected, extras = {}, {}
    for key, value in event.items():
        if key in fields:
            selected[key] = value
        else:
            extras[key] = value_digest(value)
    return selected, object_digest(extras)


def event_signature(event):
    """Compare decoded content, including extras discarded by the reader."""
    if isinstance(event, _ProjectedEvent):
        selected, extras = event, event.extras
    else:
        selected, extras = _split_event(event)
    return json.dumps(selected, sort_keys=True, allow_nan=False), extras


class EventReader:
    """Read full records with a wire limit, or project without a line-size cap."""

    def __init__(self, limit=1 << 20, *, project=False):
        if limit < 1:
            raise ValueError("limit must be positive")
        self.limit = limit
        self.project = project
        self.buffer_limit = min(limit, 4096) if project else limit
        self.pending = bytearray()
        self.parser = None
        self.error = None
        self.line_size = 0
        self.offset = 0
        self.closed = False

    def _append(self, data):
        self.line_size += len(data)
        if self.error is not None:
            return
        if self.parser is None and self.line_size <= self.buffer_limit:
            self.pending.extend(data)
        elif not self.project:
            raise ValueError(f"record too long at byte {self.offset}")
        else:
            try:
                if self.parser is None:
                    self.parser = ProjectedJSON(_PROJECTED, _STRING_FIELDS)
                    self.parser.write(self.pending)
                    self.pending.clear()
                self.parser.write(data)
            except ValueError as error:
                self.error = str(error)
                self.parser = None
                self.pending.clear()

    def _record(self):
        if self.error is not None:
            raise ValueError(self.error)
        if self.parser is None:
            if not self.pending.strip(b" \t\r"):
                return None
            try:
                event = json.loads(self.pending.decode("utf-8"), object_pairs_hook=unique_keys,
                                   parse_constant=finite_constant, parse_float=finite_float)
                validate(event)
                if not self.project:
                    return event
                event, extras = _split_event(event)
            except RecursionError:
                if not self.project:
                    raise
                self.parser = ProjectedJSON(_PROJECTED, _STRING_FIELDS)
                self.parser.write(self.pending)
        if self.parser is not None:
            event, extras = self.parser.finish()
            if event is None:
                return None
            validate(event)
        return _ProjectedEvent(event, extras) if extras is not None else event

    def feed(self, chunk):
        if self.closed:
            raise ValueError("reader is closed")
        view = memoryview(chunk)
        start = 0
        while start < len(chunk):
            newline = chunk.find(b"\n", start)
            end = len(chunk) if newline < 0 else newline
            self._append(view[start:end])
            if newline < 0:
                break
            offset = self.offset
            self.offset += self.line_size + 1
            start = newline + 1
            try:
                event = self._record()
            except (ValueError, RecursionError) as error:
                raise ValueError(f"invalid event at byte {offset}: {error}") from error
            finally:
                self.pending.clear()
                self.parser = self.error = None
                self.line_size = 0
            if event is not None:
                yield event

    def finish(self):
        self.closed = True
        if self.line_size:
            raise ValueError(f"truncated record at byte {self.offset}")


def validate(event):
    if not isinstance(event, dict):
        raise ValueError("record must be an object")
    kind = event.get("type")
    if not isinstance(kind, str) or kind not in _REQUIRED:
        raise ValueError("unknown event type")
    for field in _REQUIRED[kind]:
        value = event.get(field)
        if field in _INTEGER_FIELDS:
            valid = type(value) is int and 0 <= value < 2 ** 63
        elif field in _NUMBER_FIELDS:
            valid = type(value) in (int, float) and abs(value) <= 1e100 and math.isfinite(value)
        else:
            valid = isinstance(value, str) and bool(value)
            if valid:
                value.encode("utf-8")
        if not valid:
            raise ValueError(f"invalid {field}")
    if kind == "label" and event["label"] not in (0,1):
        raise ValueError("label must be binary")
    if kind == "impression" and not 0 <= event["score"] <= 1:
        raise ValueError("score must be a probability")
    key = "effective" if kind == "feature" else "time"
    if event["seen"] < event[key]:
        raise ValueError("publication predates event")


def encode(events):
    return b"".join((json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n").encode()
                    for record in events)
