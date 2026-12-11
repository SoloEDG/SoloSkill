"""Entity-level many-to-many training, separate from occurrence semantics."""
import os
import time
import tracemalloc
import numpy as np
from .engine import Trainer
from .schedule import balanced, shard
from .towers import encode, pullback
from .state import commit
from .gradients import collect, parameter_sum
from .transport import Session, worker_receive


def graph(pairs, params, world=1, counts=None, owners=None):
    """Canonical IDs/edges; default owner is first record shard containing an ID.

    owners, when supplied, is {'left': {id: rank}, 'right': {id: rank}}.
    Every entity must have exactly one explicit owner, including empty ranks.
    """
    counts = balanced(len(pairs), world) if counts is None else counts
    if len(counts) != world:
        raise ValueError('one record count per worker required')
    pieces = shard(pairs, counts)
    vectors = {'left': {}, 'right': {}}
    assignment = {'left': {}, 'right': {}}
    edges = set()
    for rank, part in enumerate(pieces):
        for p in part:
            for side in vectors:
                identity = getattr(p, side + '_id')
                value = np.asarray(getattr(p, side), dtype=np.float64)
                if not isinstance(identity, str) or not identity:
                    raise ValueError('nonempty entity identity required')
                if value.shape != (params[side + '_w1'].shape[0],) or not np.isfinite(value).all():
                    raise ValueError('invalid entity vector')
                value = tuple(value)
                if identity in vectors[side] and vectors[side][identity] != value:
                    raise ValueError('conflicting entity vector: ' + identity)
                vectors[side][identity] = value
                assignment[side].setdefault(identity, rank)
            edges.add((p.left_id, p.right_id))
    ids = {s: sorted(vectors[s]) for s in vectors}
    if owners is not None:
        if set(owners) != set(vectors):
            raise ValueError('owners require both sides')
        for s in vectors:
            if set(owners[s]) != set(ids[s]) or any(type(r) is not int or not 0 <= r < world for r in owners[s].values()):
                raise ValueError('invalid entity owners')
        assignment = owners
    indices = {s: {identity: i for i, identity in enumerate(ids[s])} for s in vectors}
    neighbors = {s: [[] for _ in ids[s]] for s in vectors}
    for l, r in sorted(edges):
        i, j = indices['left'][l], indices['right'][r]
        neighbors['left'][i].append(j)
        neighbors['right'][j].append(i)
    local = []
    for rank in range(world):
        part = []
        for s in ('left', 'right'):
            ix = np.array([i for i, identity in enumerate(ids[s]) if assignment[s][identity] == rank], dtype=np.int64)
            x = np.asarray([vectors[s][ids[s][i]] for i in ix], dtype=np.float64).reshape(-1, params[s + '_w1'].shape[0])
            part.append((ix, x))
        local.append(part)
    return ids, neighbors, local


def entity_loss(a, b, indices, neighbors, log_scale, block=32):
    """Each local anchor uses ALL opposite entities, normalized globally."""
    if not np.isfinite(log_scale) or not -12 <= log_scale <= 12:
        raise ValueError('log scale outside supported range')
    scale = np.exp(log_scale)
    ga, gb = np.zeros_like(a), np.zeros_like(b)
    losses = [0., 0.]
    gs = 0.
    for direction, (x, y, gx, gy, side) in enumerate(((a,b,ga,gb,'left'), (b,a,gb,ga,'right'))):
        ix = indices[direction]
        for start in range(0, len(ix), block):
            rows = ix[start:start+block]
            scores = (x[rows] @ y.T) * scale
            peak = scores.max(axis=1)
            prob = np.exp(scores - peak[:, None])
            den = prob.sum(axis=1)
            prob /= den[:, None]
            for k, row in enumerate(rows):
                positive = neighbors[side][row]
                losses[direction] += float(np.log(den[k]) + peak[k] - scores[k, positive].mean()) / len(x)
                prob[k, positive] -= 1. / len(positive)
            prob /= 2 * len(x)
            gs += float(np.sum(prob * scores))
            gx[rows] += (prob @ y) * scale
            gy += (prob.T @ x[rows]) * scale
    return losses, ga, gb, gs


def _entity_worker(conn):
    try:
        while True:
            msg = conn.recv()
            if msg is None:
                return
            step, phase, payload = msg
            if phase != 'start':
                raise RuntimeError('expected start')
            local, params, scale, crash = payload
            if crash:
                os._exit(23)
            tracemalloc.start()
            (li, lx), (ri, rx) = local
            a, ca = encode(lx, params, 'left')
            b, cb = encode(rx, params, 'right')
            conn.send((step, 'features', (a, b, os.getpid(), (li, ri))))
            aa, bb, neighbors = worker_receive(conn, step, 'global')
            result = entity_loss(aa, bb, (li, ri), neighbors, scale)
            conn.send((step, 'contribution', result))
            ga, gb = worker_receive(conn, step, 'owned_gradient')
            pg = pullback(ga, ca, params, 'left')
            pg.update(pullback(gb, cb, params, 'right'))
            # Serialization and unfinished outputs remain inside the measured scope.
            conn.send((step, 'parameter_gradient', pg))
            worker_receive(conn, step, 'committed')
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            conn.send((step, 'peak', peak))
            del msg, payload, local, params, li, ri, lx, rx, a, b, ca, cb, aa, bb, neighbors, result, ga, gb, pg
    except (EOFError, BrokenPipeError):
        pass
    finally:
        conn.close()


class EntityTrainer(Trainer):
    """Real processes encode and backpropagate only their assigned entities."""
    def _start(self):
        import multiprocessing as mp
        context = mp.get_context('spawn')
        for _ in range(self.world):
            parent, child = context.Pipe()
            p = context.Process(target=_entity_worker, args=(child,), daemon=True)
            p.start()
            child.close()
            self._workers.append(p)
            self._connections.append(parent)

    def step(self, state, pairs, counts=None, crash_rank=None, owners=None):
        ids, neighbors, local = graph(pairs, state.params, self.world, counts, owners)
        if not pairs:
            return state, {'loss': 0., 'directional_losses': [0., 0.], 'skipped': True, 'worker_pids': []}
        if not self._workers:
            self._start()
        self._counter += 1
        session = Session(self._connections, self._counter, self.timeout)
        start = time.perf_counter()
        try:
            for rank, part in enumerate(local):
                session.send(rank, 'start', (part, state.params, state.log_scale, rank == crash_rank))
            features = session.receive('features')
            width = state.params['left_w2'].shape[1]
            a = np.empty((len(ids['left']), width))
            b = np.empty((len(ids['right']), width))
            for rank, f in enumerate(features):
                a[local[rank][0][0]] = f[0]
                b[local[rank][1][0]] = f[1]
            for rank in range(self.world):
                session.send(rank, 'global', (a, b, neighbors))
            contributions = session.receive('contribution')
            ga = collect([x[1] for x in contributions], len(a))
            gb = collect([x[2] for x in contributions], len(b))
            for rank, part in enumerate(local):
                session.send(rank, 'owned_gradient', (ga[part[0][0]], gb[part[1][0]]))
            gradients = parameter_sum(session.receive('parameter_gradient'), state.params)
            gs = sum(x[3] for x in contributions)
            updated = commit(state, gradients, gs)
            for rank in range(self.world):
                session.send(rank, 'committed', None)
            peaks = session.receive('peak')
            losses = np.sum([x[0] for x in contributions], axis=0).tolist()
            return updated, dict(loss=sum(losses)/2, directional_losses=losses,
                gradients=gradients, scale_gradient=gs, worker_pids=[x[2] for x in features],
                encoded_ids=[{s: [ids[s][i] for i in f[3][j]] for j,s in enumerate(('left','right'))} for f in features],
                worker_traced_peak_bytes=peaks, wire_bytes_sent=session.bytes_sent,
                seconds=time.perf_counter()-start)
        except BaseException:
            self.close()
            raise


def entity_reference(state, pairs):
    """Independent dense full-entity objective (no blocked/local objective calls)."""
    ids, neighbors, local = graph(pairs, state.params)
    if not pairs:
        return state, {'loss': 0., 'directional_losses': [0., 0.]}
    a, ca = encode(local[0][0][1], state.params, 'left')
    b, cb = encode(local[0][1][1], state.params, 'right')
    scores = np.exp(state.log_scale) * (a @ b.T)
    ds = np.zeros_like(scores)
    losses = []
    for side, s in (('left', scores), ('right', scores.T)):
        target = np.zeros_like(s)
        for row, positive in enumerate(neighbors[side]):
            target[row, positive] = 1. / len(positive)
        shifted = s - s.max(axis=1, keepdims=True)
        exp = np.exp(shifted)
        den = exp.sum(axis=1, keepdims=True)
        logprob = shifted - np.log(den)
        losses.append(float(-np.sum(target * logprob) / len(s)))
        derivative = (exp / den - target) / (2 * len(s))
        ds += derivative if side == 'left' else derivative.T
    gs = float(np.sum(ds * scores))
    ga = (ds @ b) * np.exp(state.log_scale)
    gb = (ds.T @ a) * np.exp(state.log_scale)
    pg = pullback(ga, ca, state.params, 'left')
    pg.update(pullback(gb, cb, state.params, 'right'))
    return commit(state, pg, gs), dict(loss=sum(losses)/2, directional_losses=losses, gradients=pg, scale_gradient=gs)
