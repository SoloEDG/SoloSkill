"""Stream headered CSV impression batches without inferring batch boundaries."""
import csv

from .events import CSVImpression, CSVSpan, validate


IMPRESSION_COLUMNS = ("id", "entity", "time", "seen", "cohort", "group", "score")
FIELD_START, UNQUOTED, QUOTED, AFTER_QUOTE, AFTER_CR = range(5)
COMMA, QUOTE, CR, LF = b',"\r\n'
READ_LIMIT = 64 * 1024


class CSVEventReader:
    """Drain each feed() and finish_batch() iterator before the next call."""

    def __init__(self, limit=READ_LIMIT, *, on_error=None):
        if limit < 1:
            raise ValueError("limit must be positive")
        self.limit = limit
        self.on_error = on_error
        self.offset = 0
        self.pending = bytearray()
        self._reset_batch()

    def _reset_batch(self):
        self.start = self.offset
        self.columns = None
        self.state = FIELD_START
        self.failed = False

    def _fail(self, message):
        self.pending.clear()
        self.failed = True
        if self.on_error is not None:
            self.on_error(f"invalid CSV at byte {self.start}: {message}")

    def _complete(self, end):
        event = None
        try:
            fields = next(csv.reader((self.pending.decode("utf-8"),), strict=True))
            if self.columns is None:
                if len(set(fields)) != len(fields) or "" in fields:
                    raise ValueError("empty or duplicate column name")
                missing = [name for name in IMPRESSION_COLUMNS if name not in fields]
                if missing:
                    raise ValueError(f"missing columns: {', '.join(missing)}")
                self.columns = fields
            else:
                if len(fields) != len(self.columns):
                    raise ValueError(f"expected {len(self.columns)} columns, got {len(fields)}")
                values = dict(zip(self.columns, fields))
                event = CSVImpression({
                    "type": values.get("type", "impression"),
                    "id": values["id"], "entity": values["entity"],
                    "time": int(values["time"]), "seen": int(values["seen"]),
                    "cohort": values["cohort"], "group": values["group"],
                    "score": float(values["score"]),
                }, CSVSpan(self.start, end))
                if event["type"] != "impression":
                    raise ValueError("CSV event type must be impression")
                validate(event)
        except (ValueError, csv.Error) as error:
            self._fail(str(error))
            return None
        self.pending.clear()
        self.start = end
        self.state = FIELD_START
        return event

    def feed(self, chunk):
        base = self.offset
        self.offset += len(chunk)
        if self.failed:
            return
        for index, byte in enumerate(chunk):
            if self.state == AFTER_CR and byte != LF:
                event = self._complete(base + index)
                if self.failed:
                    return
                if event is not None:
                    yield event
            if len(self.pending) == self.limit:
                self._fail("record too long")
                return
            self.pending.append(byte)
            if self.state == QUOTED:
                if byte == QUOTE:
                    self.state = AFTER_QUOTE
            elif self.state == AFTER_QUOTE and byte == QUOTE:
                self.state = QUOTED
            elif byte == LF:
                event = self._complete(base + index + 1)
                if self.failed:
                    return
                if event is not None:
                    yield event
            elif byte == CR:
                self.state = AFTER_CR
            elif byte == COMMA:
                self.state = FIELD_START
            elif self.state == AFTER_QUOTE:
                self._fail("expected delimiter after closing quote")
                return
            elif self.state == FIELD_START:
                self.state = QUOTED if byte == QUOTE else UNQUOTED

    def finish_batch(self):
        """End a batch at the current byte offset, including at EOF."""
        event = None
        if not self.failed:
            if self.state == QUOTED:
                self._fail("unterminated quoted field")
            elif self.pending:
                event = self._complete(self.offset)
            elif self.columns is None:
                self._fail("missing header")
        self._reset_batch()
        if event is not None:
            yield event


def read_csv_events(stream, chunk_size=8192, *, batch_sizes=None, on_error=None):
    """Read a binary stream of concatenated batches, framed by their byte lengths."""
    if chunk_size < 1:
        raise ValueError("chunk_size must be positive")
    chunk_size = min(chunk_size, READ_LIMIT)
    reader = CSVEventReader(on_error=on_error)
    if batch_sizes is None:
        for chunk in iter(lambda: stream.read(chunk_size), b""):
            yield from reader.feed(chunk)
        yield from reader.finish_batch()
        return

    for size in batch_sizes:
        if size < 1:
            raise ValueError("CSV batch size must be positive")
        remaining = size
        while remaining:
            chunk = stream.read(min(remaining, chunk_size))
            if not chunk:
                if on_error is not None:
                    on_error(f"truncated CSV batch at byte {reader.offset}: {remaining} bytes missing")
                return
            remaining -= len(chunk)
            yield from reader.feed(chunk)
        yield from reader.finish_batch()
    if stream.read(1) and on_error is not None:
        on_error(f"unexpected data after final CSV batch at byte {reader.offset}")
