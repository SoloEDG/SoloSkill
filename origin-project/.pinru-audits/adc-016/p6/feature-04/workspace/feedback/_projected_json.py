"""Incremental JSON validation and scalar projection for oversized records."""
import codecs
import hashlib
import json
import math
import re


_SPACE = " \t\r"
_STRING_RUN = re.compile(r'[^"\\\x00-\x1f]+')
_ATOM_RUN = re.compile(r'[^ \t\r,\]}:]+')
_HEX = re.compile(r'[0-9a-fA-F]{4}')
_ESCAPES = dict(zip('"\\/bfnrt', '"\\/\b\f\n\r\t'))


def finite_float(token):
    value = float(token)
    if not math.isfinite(value):
        raise ValueError("number outside finite float range")
    return value


def finite_constant(token):
    raise ValueError(f"non-finite JSON constant {token}")


def _encoded(text):
    return text.encode("utf-8", "surrogatepass")


def scalar_digest(value):
    if isinstance(value, str):
        digest = hashlib.sha256(b's')
        digest.update(_encoded(value))
        return digest.digest()
    return hashlib.sha256(b'v' + json.dumps(value, allow_nan=False).encode("ascii")).digest()


def object_digest(members):
    digest = hashlib.sha256(b'o')
    for key in sorted(members):
        digest.update(scalar_digest(key))
        digest.update(members[key])
    return digest.digest()


def value_digest(value):
    if isinstance(value, dict):
        return object_digest({key: value_digest(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        digest = hashlib.sha256(b'a')
        for item in value:
            digest.update(value_digest(item))
        return digest.digest()
    return scalar_digest(value)


class _String:
    """Hash decoded text; buffer UTF-8 only for keys and candidate strings."""

    def __init__(self, capture):
        self.parts = [] if capture else None
        self.buffer = bytearray() if capture else None
        self.digest = hashlib.sha256(b's')
        self.high = ""
        self.escape = None

    def append(self, text):
        if self.high:
            if 0xDC00 <= ord(text[0]) <= 0xDFFF:
                text = chr(0x10000 + ((ord(self.high) - 0xD800) << 10)
                           + ord(text[0]) - 0xDC00) + text[1:]
            else:
                text = self.high + text
            self.high = ""
        if 0xD800 <= ord(text[-1]) <= 0xDBFF:
            self.high, text = text[-1], text[:-1]
        self.write(_encoded(text))

    def write(self, data):
        self.digest.update(data)
        if self.buffer is not None:
            self.buffer.extend(data)
            if len(self.buffer) >= 4096:
                self.parts.append(bytes(self.buffer))
                self.buffer.clear()

    def scan(self, text, pos):
        while pos < len(text):
            char = text[pos]
            if self.escape is not None:
                if not self.escape and char != 'u':
                    if char not in _ESCAPES:
                        raise ValueError("invalid string escape")
                    self.append(_ESCAPES[char])
                    self.escape = None
                else:
                    self.escape += char
                    if len(self.escape) == 5:
                        digits = self.escape[1:]
                        if not _HEX.fullmatch(digits):
                            raise ValueError("invalid Unicode escape")
                        self.append(chr(int(digits, 16)))
                        self.escape = None
                pos += 1
            elif char == '"':
                self.write(_encoded(self.high))
                return pos + 1, True
            elif char == '\\':
                self.escape = ""
                pos += 1
            else:
                match = _STRING_RUN.match(text, pos)
                if match is None:
                    raise ValueError("unescaped control character")
                self.append(match[0])
                pos = match.end()
        return pos, False

    def text(self):
        if not self.parts:
            return self.buffer.decode("utf-8", "surrogatepass")
        return b"".join([*self.parts, self.buffer]).decode("utf-8", "surrogatepass")


class _Frame:
    def __init__(self, is_object):
        self.members = {} if is_object else None
        self.digest = None if is_object else hashlib.sha256(b'a')
        self.key = None
        self.state = "first"

    def accept(self, digest):
        if self.members is None:
            self.digest.update(digest)
        else:
            self.members[self.key] = digest
        self.state = "separator"


class ProjectedJSON:
    def __init__(self, fields, string_fields):
        self.fields = fields
        self.candidates = set().union(*fields.values())
        self.string_fields = string_fields
        self.decoder = codecs.getincrementaldecoder("utf-8")()
        self.frames = []
        self.root = None
        self.values = {}
        self.token = None

    def write(self, data):
        for start in range(0, len(data), 4096):
            self.scan(self.decoder.decode(data[start:start + 4096]))

    def scan(self, text):
        pos = 0
        while pos < len(text):
            if isinstance(self.token, _String):
                pos, done = self.token.scan(text, pos)
                if done:
                    string, self.token = self.token, None
                    frame = self.frames[-1]
                    if frame.state in ("first", "key") and frame.members is not None:
                        frame.key = string.text()
                        if frame.key in frame.members:
                            raise ValueError(f"duplicate key {frame.key!r}")
                        frame.state = "colon"
                    else:
                        self.accept(string.digest.digest(), string if string.buffer is not None else None)
                continue
            if self.token is not None:
                match = _ATOM_RUN.match(text, pos)
                if match:
                    self.token.append(match[0])
                    pos = match.end()
                if pos < len(text):
                    value = json.loads("".join(self.token), parse_float=finite_float,
                                       parse_constant=finite_constant)
                    self.token = None
                    self.accept(scalar_digest(value), value)
                continue
            char = text[pos]
            pos += 1
            if char in _SPACE:
                continue
            if not self.frames:
                if self.root is not None:
                    raise ValueError("trailing content")
                if char != '{':
                    raise ValueError("record must be an object")
                self.frames.append(_Frame(True))
                continue
            frame = self.frames[-1]
            is_object = frame.members is not None
            end = '}' if is_object else ']'
            if char == end and frame.state in ("first", "separator"):
                self.frames.pop()
                if self.frames:
                    self.accept(object_digest(frame.members) if is_object else frame.digest.digest(), None)
                else:
                    self.root = frame.members
            elif frame.state == "separator" and char == ',':
                frame.state = "key" if is_object else "value"
            elif frame.state == "colon" and char == ':':
                frame.state = "value"
            elif is_object and frame.state in ("first", "key") and char == '"':
                self.token = _String(capture=True)
            elif frame.state == "value" or (not is_object and frame.state == "first"):
                if char == '"':
                    self.token = _String(capture=len(self.frames) == 1 and frame.key in self.string_fields
                                         and frame.key in self.candidates)
                elif char in '{[':
                    self.frames.append(_Frame(char == '{'))
                elif char in '-0123456789tfn':
                    self.token = [char]
                else:
                    raise ValueError("invalid JSON value")
            else:
                raise ValueError("invalid JSON structure")

    def accept(self, digest, value):
        frame = self.frames[-1]
        if len(self.frames) == 1 and frame.key in self.candidates:
            if frame.key == "type" and isinstance(value, _String):
                value = value.text()
                if value in self.fields:
                    self.candidates = self.fields[value]
                    self.values = {key: item for key, item in self.values.items() if key in self.candidates}
            self.values[frame.key] = value
        frame.accept(digest)

    def finish(self):
        self.scan(self.decoder.decode(b"", final=True))
        if self.frames:
            raise ValueError("incomplete JSON object")
        if self.root is None:
            return None, None
        fields = self.fields.get(self.values.get("type"), ())
        values = {key: value.text() if isinstance(value, _String) else value
                  for key, value in self.values.items() if key in fields}
        extras = {key: digest for key, digest in self.root.items() if key not in fields}
        return values, object_digest(extras) if extras else None
