"""Row-tiled exact occurrence training with local activation recomputation.

Only embeddings and owned feature derivatives survive between phases. Tiles
bound hidden activations and anchor-by-global-key comparisons independently
of the number of occurrences owned by a worker.
"""
import numpy as np
from .towers import encode, pullback


def padded(x, rows):
    if len(x) == rows:return x
    out = np.zeros((rows, x.shape[1]), dtype=x.dtype)
    out[:len(x)] = x
    return out


def features(x, params, side, rows):
    out = np.empty((len(x), params[side + '_w2'].shape[1]))
    for start in range(0, len(x), rows):
        y, cache = encode(padded(x[start:start + rows], rows), params, side)
        out[start:start + rows] = y[:len(out[start:start + rows])]
        del y, cache
    return out


def backward(x, grad, params, side, rows, bias):
    result = {k: np.zeros_like(v) for k, v in params.items() if k.startswith(side + '_')}
    for start in range(0, len(x), rows):
        y, cache = encode(padded(x[start:start + rows], rows), params, side)
        piece = pullback(padded(grad[start:start + rows], rows), cache, params, side, bias)
        for k, value in piece.items():
            if not k.endswith('_b1'):result[k] += value
        del y, cache, piece, value
    return result


def owned_objective(left, right, indices, log_scale, rows):
    """Compute owned feature derivatives against every anchor, without reductions
    across ranks. A first streaming pass records each global softmax normalizer;
    the second forms row and column tiles of its Jacobian.
    """
    n = len(left)
    if not np.isfinite(log_scale) or not -12 <= log_scale <= 12:
        raise ValueError('log scale outside supported range')
    scale = np.exp(log_scale)
    normalizers = []
    for a, b in ((left, right), (right, left)):
        peak = np.empty((n, 1)); den = np.empty((n, 1))
        for start in range(0, n, rows):
            stop = min(start + rows, n)
            scores = (a[start:stop] @ b.T) * scale
            peak[start:stop] = scores.max(axis=1, keepdims=True)
            den[start:stop] = np.exp(scores - peak[start:stop]).sum(axis=1, keepdims=True)
        normalizers.append((peak, den))
    ga = np.zeros((len(indices), left.shape[1])); gb = np.zeros_like(ga)
    loss = gs = 0.
    for a, b, out, keys, (peak, den) in (
            (left, right, ga, gb, normalizers[0]),
            (right, left, gb, ga, normalizers[1])):
        for start in range(0, len(indices), rows):
            actual = min(rows, len(indices) - start)
            ix = np.resize(indices[start:start + rows], rows); rr = np.arange(rows)
            scores = (a[ix] @ b.T) * scale
            prob = np.exp(scores - peak[ix]) / den[ix]
            loss += float((np.log(den[ix, 0]) + peak[ix, 0] - scores[rr, ix])[:actual].sum()) / (2*n)
            prob[rr, ix] -= 1
            ds = prob / (2*n)
            gs += float((ds * scores)[:actual].sum())
            out[start:start + actual] += ((ds @ b) * scale)[:actual]
            # Column tiles use the same full reduction dimension as reference.
            scores = (a @ b[ix].T) * scale
            prob = np.exp(scores - peak) / den
            prob[ix, rr] -= 1
            ds = prob / (2*n)
            keys[start:start + actual] += ((ds.T @ a) * scale)[:actual]
    return loss, ga, gb, gs
