"""Stream range-indexed gzip members into the existing NDJSON reader."""
from dataclasses import dataclass
from tempfile import TemporaryFile
import zlib

from .events import EventReader


BLOCK_SIZE = 64 << 10
_EMPTY = memoryview(b"")


@dataclass(frozen=True)
class ArchiveIssue:
    segment: int
    start: int
    end: int
    reason: str

    def __str__(self):
        return f"archive segment {self.segment} bytes [{self.start}, {self.end}): {self.reason}"


def _ranges(manifest):
    if not isinstance(manifest, dict) or not isinstance(manifest.get("segments"), list):
        raise ValueError("archive manifest must contain a segments array")
    previous_end = 0
    for index, segment in enumerate(manifest["segments"]):
        if not isinstance(segment, dict):
            raise ValueError(f"archive manifest segment {index} must be an object")
        start, length = segment.get("offset"), segment.get("length")
        if type(start) is not int or type(length) is not int or start < 0 or length <= 0:
            raise ValueError(f"archive manifest segment {index} needs a nonnegative offset and positive length")
        if start < previous_end:
            raise ValueError(f"archive manifest segment {index} overlaps or is out of order")
        previous_end = start + length
        yield start, previous_end


class _Wire:
    def __init__(self, chunks):
        self.chunks = iter(chunks)
        self.block = _EMPTY
        self.offset = 0

    def until(self, end):
        while self.offset < end:
            if not self.block:
                chunk = next(self.chunks, None)
                if chunk is None:
                    return
                self.block = memoryview(chunk)
                if not self.block:
                    continue
            size = min(len(self.block), end - self.offset, BLOCK_SIZE)
            piece = self.block[:size]
            self.block = self.block[size:] if size < len(self.block) else _EMPTY
            self.offset += size
            yield piece


def _stage_member(wire, start, end, staged):
    """Quarantine output on disk while consuming the entire declared range."""
    decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
    failure = None
    for piece in wire.until(end):
        if failure:
            continue
        if decoder.eof:
            failure = "trailing bytes after gzip member"
            continue
        data = piece
        while True:
            try:
                output = decoder.decompress(data, BLOCK_SIZE)
            except zlib.error as error:
                failure = f"invalid gzip member: {error}"
                break
            staged.write(output)
            if decoder.eof:
                if decoder.unused_data:
                    failure = "trailing bytes after gzip member"
                break
            data = decoder.unconsumed_tail
            if not data and len(output) < BLOCK_SIZE:
                break
    if wire.offset < end:
        received = max(0, wire.offset - start)
        return f"truncated segment: received {received} of {end - start} bytes"
    if failure:
        return failure
    if not decoder.eof:
        return "incomplete gzip member"
    return None


def archive_events(chunks, manifest, *, on_issue):
    """Yield verified events from arbitrary byte chunks; report rejected ranges to on_issue."""
    ranges = list(_ranges(manifest))
    wire = _Wire(chunks)
    reader = EventReader(defer_limit=True)
    for index, (start, end) in enumerate(ranges):
        for _ in wire.until(start):
            pass
        with TemporaryFile() as staged:
            failure = _stage_member(wire, start, end, staged)
            if failure:
                reader.gap()
                on_issue(ArchiveIssue(index, start, end, failure))
                continue
            staged.seek(0)
            for block in iter(lambda: staged.read(BLOCK_SIZE), b""):
                yield from reader.feed(block)
    reader.finish()
