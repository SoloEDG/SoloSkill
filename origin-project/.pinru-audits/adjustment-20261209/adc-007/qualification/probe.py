"""Isolated ADC-007 research probes; never imported by the frozen project."""
import argparse
import json
import math
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

import numpy as np

BASE = Path('/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-007')
sys.path.insert(0, str(BASE / 'native'))
from training import initialize, samples, train_step  # noqa: E402


def fixture(n, seed=19):
    if n % 2:
        raise ValueError('contrastive pairs require even n')
    p = initialize(8, 12, 7)
    data = samples(n, 8, seed)
    return p, data


def g2_full(p, data, microbatch, temperature=0.7, lr=0.03):
    """Conventional full similarity matrix, symmetric paired InfoNCE and exact backprop."""
    d, h = p['inputs'], p['hidden']
    x = np.asarray([row[1] for row in data], dtype=np.float64)
    w = np.asarray(p['values'], dtype=np.float64)
    a = np.concatenate([np.tanh(x[i:i + microbatch] @ w[:d * h].reshape(h, d).T + w[d * h:d * h + h])
                        for i in range(0, len(data), microbatch)])
    logits = a @ a.T / temperature
    np.fill_diagonal(logits, -1e300)
    row_max = np.max(logits, axis=1, keepdims=True)
    exp = np.exp(logits - row_max)
    prob = exp / exp.sum(axis=1, keepdims=True)
    partner = np.arange(len(data)) ^ 1
    loss = float(np.mean(-np.log(prob[np.arange(len(data)), partner])))
    ds = prob.copy()
    ds[np.arange(len(data)), partner] -= 1
    ds /= len(data)
    da = (ds + ds.T) @ a / temperature
    dz = da * (1 - a * a)
    grad = np.zeros(len(w), dtype=np.float64)
    grad[:d * h] = (dz.T @ x).reshape(-1)
    grad[d * h:d * h + h] = dz.sum(axis=0)
    return {'loss': loss, 'gradients': grad.tolist(),
            'parameters': (w - lr * grad).tolist(),
            'sample_ids': [row[0] for row in data],
            'microbatches': [[row[0] for row in data[i:i + microbatch]] for i in range(0, len(data), microbatch)],
            'array_bytes': sum(z.nbytes for z in (x, w, a, logits, row_max, exp, prob, ds, da, dz, grad))}


def g2_loss(p, data, microbatch, temperature=0.7):
    return g2_full(p, data, microbatch, temperature, 0)['loss']


def g9_clipped(p, data, microbatch, cap=0.2, lr=0.03, materialize=False):
    """Conventional exact per-example clipping using existing gradient API."""
    accum = [0.0] * len(p['values'])
    rows = []
    outputs = []
    losses = []
    partitions = []
    for i in range(0, len(data), microbatch):
        chunk = data[i:i + microbatch]
        partitions.append([row[0] for row in chunk])
        for row in chunk:
            r = train_step(p, [row], 1, 0)
            g = r['gradients']
            norm = math.sqrt(math.fsum(v * v for v in g))
            scale = min(1.0, cap / norm) if norm else 1.0
            if materialize:
                rows.append([v * scale for v in g])
            else:
                for j, value in enumerate(g):
                    accum[j] += value * scale
            outputs.extend(r['outputs'])
            losses.append(r['loss'])
    if materialize:
        for row in rows:
            for j, value in enumerate(row):
                accum[j] += value
    gradient = [v / len(data) for v in accum]
    return {'loss': math.fsum(losses) / len(data), 'outputs': outputs,
            'gradients': gradient,
            'parameters': [v - lr * g for v, g in zip(p['values'], gradient)],
            'sample_ids': [row[0] for row in data], 'microbatches': partitions}


def measure(fn, repeat):
    fn()
    times = []
    for _ in range(repeat):
        start = time.perf_counter_ns()
        result = fn()
        times.append((time.perf_counter_ns() - start) / 1e6)
    tracemalloc.start()
    result = fn()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {'wall_ms': times, 'median_wall_ms': statistics.median(times),
            'python_traced_peak_bytes': peak, 'result': result}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--round', choices=['gap', 'scale', 'boundary'], required=True)
    parser.add_argument('--n', type=int, default=64)
    parser.add_argument('--microbatch', type=int, default=7)
    parser.add_argument('--repeat', type=int, default=3)
    args = parser.parse_args()
    p, data = fixture(args.n)
    if args.round == 'gap':
        base = train_step(p, data, args.microbatch, 0)
        contrastive = g2_full(p, data, args.microbatch, lr=0)
        clipped = g9_clipped(p, data, args.microbatch, lr=0)
        report = {'baseline_keys': list(base), 'baseline_loss': base['loss'],
                  'g2_loss': contrastive['loss'], 'g2_grad_max_abs_from_baseline': max(abs(a-b) for a,b in zip(contrastive['gradients'],base['gradients'])),
                  'g9_grad_max_abs_from_baseline': max(abs(a-b) for a,b in zip(clipped['gradients'],base['gradients'])),
                  'g9_max_sample_grad_norm': max(math.sqrt(math.fsum(v*v for v in train_step(p,[row],1,0)['gradients'])) for row in data)}
    elif args.round == 'scale':
        g2 = measure(lambda: g2_full(p, data, args.microbatch), args.repeat)
        g9_materialized = measure(lambda: g9_clipped(p, data, args.microbatch, materialize=True), args.repeat)
        g9_streamed = measure(lambda: g9_clipped(p, data, args.microbatch, materialize=False), args.repeat)
        report = {'g2_full': {k:v for k,v in g2.items() if k != 'result'},
                  'g2_array_bytes': g2['result']['array_bytes'],
                  'g2_all_finite': all(math.isfinite(v) for v in [g2['result']['loss'], *g2['result']['gradients'], *g2['result']['parameters']]),
                  'g9_materialized': {k:v for k,v in g9_materialized.items() if k != 'result'},
                  'g9_streamed': {k:v for k,v in g9_streamed.items() if k != 'result'},
                  'g9_stream_vs_materialized_max_gradient_error': max(abs(a-b) for a,b in zip(g9_materialized['result']['gradients'],g9_streamed['result']['gradients']))}
    else:
        g2a = g2_full(p, data, 1)
        g2b = g2_full(p, data, args.microbatch)
        g2c = g2_full(p, data, len(data))
        g9a = g9_clipped(p, data, 1)
        g9b = g9_clipped(p, data, args.microbatch)
        g9c = g9_clipped(p, data, len(data))
        reversed_data = list(reversed(data))
        # Pairs remain adjacent when the entire sequence is reversed.
        reversed_g2 = g2_full(p, reversed_data, args.microbatch)
        reversed_g9 = g9_clipped(p, reversed_data, args.microbatch)
        g2_fd = []
        for j in (0, 7, 30, 95):
            plus = {**p, 'values': p['values'].copy()}
            minus = {**p, 'values': p['values'].copy()}
            plus['values'][j] += 1e-5
            minus['values'][j] -= 1e-5
            g2_fd.append(abs((g2_loss(plus,data,args.microbatch)-g2_loss(minus,data,args.microbatch))/2e-5 - g2b['gradients'][j]))
        extreme = [(row[0],row[1],[1e3,-1e3][i % 2]) for i,row in enumerate(data)]
        g9e = g9_clipped(p, extreme, args.microbatch)
        report = {'g2_partition_gradient_max_error': max(abs(a-b) for a,b in zip(g2a['gradients'],g2b['gradients'])),
                  'g2_whole_gradient_max_error': max(abs(a-b) for a,b in zip(g2b['gradients'],g2c['gradients'])),
                  'g2_reversed_gradient_max_error': max(abs(a-b) for a,b in zip(g2b['gradients'],reversed_g2['gradients'])),
                  'g2_finite_difference_abs_errors': g2_fd,
                  'g9_partition_gradient_max_error': max(abs(a-b) for a,b in zip(g9a['gradients'],g9b['gradients'])),
                  'g9_whole_gradient_max_error': max(abs(a-b) for a,b in zip(g9b['gradients'],g9c['gradients'])),
                  'g9_reversed_gradient_max_error': max(abs(a-b) for a,b in zip(g9b['gradients'],reversed_g9['gradients'])),
                  'g9_extreme_all_finite': all(map(math.isfinite,g9e['gradients'])),
                  'g9_extreme_gradient_l2_norm': math.sqrt(math.fsum(v*v for v in g9e['gradients']))}
    print(json.dumps({'round':args.round,'workload':vars(args),'observations':report},indent=2,allow_nan=False))


if __name__ == '__main__':
    main()
