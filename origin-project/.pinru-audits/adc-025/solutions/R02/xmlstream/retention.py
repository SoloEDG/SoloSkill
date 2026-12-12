from xml.sax.saxutils import escape, quoteattr

BLOCK_SIZE = 16384


def tag(name, attrs):
    return ('<' + name + ''.join(' ' + k + '=' + quoteattr(v)
                                for k, v in attrs.items()) + '>').encode('utf-8')


class Block:
    def __init__(self, owner, start):
        self.owner = owner
        self.start = start
        self.data = bytearray()
        self.refs = 0

    def drop(self):
        self.refs -= 1
        if not self.refs:
            self.owner.bytes_live -= len(self.data)


class Payload:
    def __init__(self, owner, prefix, start):
        self.owner = owner
        self.prefix = prefix
        self.start = start
        self.end = None
        self.blocks = []
        owner.add(len(prefix))

    def attach(self, block):
        self.blocks.append(block)
        block.refs += 1

    def __del__(self):
        self.owner.bytes_live -= len(self.prefix)
        for block in self.blocks:
            block.drop()

    def chunks(self, size):
        for i in range(0, len(self.prefix), size):
            yield self.prefix[i:i + size]
        for block in self.blocks:
            lo = max(self.start - block.start, 0)
            hi = min(self.end - block.start, len(block.data))
            while lo < hi:
                stop = min(lo + size, hi)
                yield bytes(memoryview(block.data)[lo:stop])
                lo = stop


class Retention:
    """One copy of body bytes, shared by selected roots and their readers."""
    def __init__(self):
        self.active = {}
        self.bytes_live = 0
        self.peak_bytes = 0
        self.position = 0
        self.tail = None

    def add(self, count):
        self.bytes_live += count
        self.peak_bytes = max(self.peak_bytes, self.bytes_live)

    def _append(self, data):
        if not self.active:
            return
        offset = 0
        while offset < len(data):
            if self.tail is None or len(self.tail.data) == BLOCK_SIZE:
                self.tail = Block(self, self.position)
                for payload in self.active.values():
                    payload.attach(self.tail)
            n = min(BLOCK_SIZE - len(self.tail.data), len(data) - offset)
            self.tail.data.extend(memoryview(data)[offset:offset + n])
            self.position += n
            self.add(n)
            offset += n

    def start(self, frame, attrs, scope, selected):
        self._append(tag(frame.raw_name, attrs))
        if selected:
            copied = dict(attrs)
            for prefix, uri in scope.items():
                if prefix != 'xml':
                    copied['xmlns' + (':' + prefix if prefix else '')] = uri
            payload = Payload(self, tag(frame.raw_name, copied), self.position)
            if self.tail is not None:
                payload.attach(self.tail)
            self.active[frame.node_id] = payload

    def text(self, value):
        if self.active:
            # Literal CR must survive reparsing (XML normalizes literal CR).
            self._append(escape(value).replace('\r', '&#13;').encode('utf-8'))

    def end(self, frame):
        self._append(('</' + frame.raw_name + '>').encode('utf-8'))
        payload = self.active.pop(frame.node_id, None)
        if payload is not None:
            payload.end = self.position
        # Never retain a block solely through the writer's tail.
        if not self.active:
            self.tail = None
        return payload

    def cancel(self, node_id):
        self.active.pop(node_id, None)
        if not self.active:
            self.tail = None

    def abort(self):
        self.active.clear()
        self.tail = None
