"""G1/G5 isolated, same-semantics conventional references for ADC-007."""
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


def data(n, d=8):
    rows = samples(n, d, 19)
    x = np.asarray([r[1] for r in rows], dtype=np.float64)
    y = np.asarray([r[2] for r in rows], dtype=np.float64)
    return rows, x, y


def measure(fn, repeat):
    fn()
    times = []
    for _ in range(repeat):
        start = time.perf_counter_ns()
        out = fn()
        times.append((time.perf_counter_ns() - start) / 1e6)
    tracemalloc.start()
    out = fn()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {'wall_ms': times, 'median_wall_ms': statistics.median(times),
            'python_traced_peak_bytes': peak, 'output': out}


def deep_parameters(depth, width, d=8):
    rng = np.random.default_rng(7)
    dims = [d] + [width] * depth
    weights = [rng.normal(0, 0.05 / math.sqrt(dims[i]), (dims[i+1], dims[i])) for i in range(depth)]
    biases = [rng.normal(0, .01, dims[i+1]) for i in range(depth)]
    head = rng.normal(0, .05 / math.sqrt(width), width)
    return weights, biases, head, 0.01


def deep_step(params, x, y, checkpoint=None, lr=.03):
    """Exact deep tanh MSE/SGD, either retain all activations or segment recompute."""
    weights, biases, head, out_bias = params
    depth = len(weights)
    if checkpoint is None:
        acts = [x]
        for w, b in zip(weights, biases):
            acts.append(np.tanh(acts[-1] @ w.T + b))
        top = acts[-1]
        saved_bytes = sum(a.nbytes for a in acts)
        checkpoints = None
    else:
        checkpoints = {0: x}
        top = x
        for j, (w, b) in enumerate(zip(weights, biases), 1):
            top = np.tanh(top @ w.T + b)
            if j % checkpoint == 0 or j == depth:
                checkpoints[j] = top
        saved_bytes = sum(a.nbytes for a in checkpoints.values())
        acts = None
    pred = top @ head + out_bias
    residual = pred - y
    loss = float(np.mean(residual * residual))
    dy = 2 * residual / len(y)
    head_grad = top.T @ dy
    out_bias_grad = float(dy.sum())
    backward = dy[:, None] * head[None, :]
    grad_w = [None] * depth
    grad_b = [None] * depth
    peak_saved_bytes = saved_bytes
    if checkpoint is None:
        for j in range(depth - 1, -1, -1):
            dz = backward * (1 - acts[j + 1] ** 2)
            grad_w[j] = dz.T @ acts[j]
            grad_b[j] = dz.sum(axis=0)
            backward = dz @ weights[j]
    else:
        boundaries = sorted(checkpoints)
        for segment in range(len(boundaries) - 2, -1, -1):
            start, end = boundaries[segment:segment + 2]
            local = [checkpoints[start]]
            for j in range(start, end):
                local.append(np.tanh(local[-1] @ weights[j].T + biases[j]))
            peak_saved_bytes = max(peak_saved_bytes, saved_bytes + sum(a.nbytes for a in local[1:-1]))
            for j in range(end - 1, start - 1, -1):
                dz = backward * (1 - local[j-start+1] ** 2)
                grad_w[j] = dz.T @ local[j-start]
                grad_b[j] = dz.sum(axis=0)
                backward = dz @ weights[j]
    updates = [w - lr * g for w, g in zip(weights, grad_w)]
    updates += [b - lr * g for b, g in zip(biases, grad_b)]
    updates += [head - lr * head_grad, np.asarray([out_bias - lr * out_bias_grad])]
    gradients = grad_w + grad_b + [head_grad, np.asarray([out_bias_grad])]
    return {'loss': loss, 'outputs': pred, 'gradients': gradients, 'parameters': updates,
            'activation_bytes_retained': saved_bytes, 'activation_bytes_peak_accounted': peak_saved_bytes}


def deep_micro_step(params, x, y, microbatch, checkpoint=None, lr=.03):
    """Baseline-equivalent microbatch accumulation with one final parameter update."""
    weights, biases, head, out_bias = params
    initial = [*weights, *biases, head, np.asarray([out_bias])]
    aggregate = [np.zeros_like(v) for v in initial]
    outputs = []
    loss = 0.0
    peak_activation = 0
    for i in range(0, len(y), microbatch):
        sub = deep_step(params, x[i:i+microbatch], y[i:i+microbatch], checkpoint, 0)
        fraction = len(y[i:i+microbatch]) / len(y)
        loss += fraction * sub['loss']
        for target, source in zip(aggregate, sub['gradients']):
            target += fraction * source
        outputs.append(sub['outputs'])
        peak_activation = max(peak_activation, sub['activation_bytes_peak_accounted'])
    return {'loss':loss,'outputs':np.concatenate(outputs),'gradients':aggregate,
            'parameters':[v-lr*g for v,g in zip(initial,aggregate)],
            'activation_bytes_peak_accounted':peak_activation}


def batchnorm_parameters(d=8, h=12):
    p = initialize(d,h,7)
    v = np.asarray(p['values'], dtype=np.float64)
    return v[:d*h].reshape(h,d), v[d*h:d*h+h], v[d*h+h:d*h+2*h], v[-1]


def batchnorm_step(params, x, y, microbatch=None, lr=.03, eps=1e-5):
    """Full batch or exact global-stat, multi-pass microbatch implementation."""
    w, b, head, out_bias = params
    n, d = x.shape
    h = len(b)
    chunk = n if microbatch is None else microbatch
    if microbatch is None:
        z = x @ w.T + b
        mean = z.mean(axis=0)
        var = ((z - mean) ** 2).mean(axis=0)
        inv = 1 / np.sqrt(var + eps)
        norm = (z - mean) * inv
        a = np.tanh(norm)
        pred = a @ head + out_bias
        dy = 2 * (pred - y) / n
        da = dy[:, None] * head[None, :] * (1 - a * a)
        dz = (da - da.mean(axis=0) - norm * (da * norm).mean(axis=0)) * inv
        gw = dz.T @ x
        gb = dz.sum(axis=0)
        gh = a.T @ dy
        go = float(dy.sum())
        retained = sum(v.nbytes for v in (z,norm,a,pred,dy,da,dz))
    else:
        # Two global-stat passes, then a backward-summary pass and a final gradient pass.
        mean = np.zeros(h)
        for i in range(0,n,chunk): mean += (x[i:i+chunk] @ w.T + b).sum(axis=0) / n
        var = np.zeros(h)
        for i in range(0,n,chunk):
            centered = x[i:i+chunk] @ w.T + b - mean
            var += (centered * centered).sum(axis=0) / n
        inv = 1 / np.sqrt(var + eps)
        sum_da = np.zeros(h)
        sum_da_norm = np.zeros(h)
        gh = np.zeros(h)
        go = 0.0
        preds = []
        losses = []
        for i in range(0,n,chunk):
            norm = (x[i:i+chunk] @ w.T + b - mean) * inv
            a = np.tanh(norm)
            pred = a @ head + out_bias
            dy = 2 * (pred - y[i:i+chunk]) / n
            da = dy[:,None] * head[None,:] * (1-a*a)
            sum_da += da.sum(axis=0)
            sum_da_norm += (da * norm).sum(axis=0)
            gh += a.T @ dy
            go += float(dy.sum())
            preds.append(pred)
            losses.append(float(np.sum((pred-y[i:i+chunk])**2)))
        pred = np.concatenate(preds)
        gw = np.zeros_like(w)
        gb = np.zeros_like(b)
        for i in range(0,n,chunk):
            norm = (x[i:i+chunk] @ w.T + b - mean) * inv
            a = np.tanh(norm)
            dy = 2*(pred[i:i+chunk]-y[i:i+chunk])/n
            da = dy[:,None] * head[None,:] * (1-a*a)
            dz = (da - sum_da/n - norm*sum_da_norm/n)*inv
            gw += dz.T @ x[i:i+chunk]
            gb += dz.sum(axis=0)
        retained = sum(v.nbytes for v in preds) + pred.nbytes
    loss = float(np.mean((pred-y)**2))
    gradients = [gw,gb,gh,np.asarray([go])]
    updates = [w-lr*gw,b-lr*gb,head-lr*gh,np.asarray([out_bias-lr*go])]
    return {'loss':loss,'outputs':pred,'gradients':gradients,'parameters':updates,
            'mean':mean,'variance':var,'retained_output_bytes':retained}


def max_diff(a,b):
    return max(float(np.max(np.abs(x-y))) for x,y in zip(a,b))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--goal',choices=['g1','g5'],required=True)
    parser.add_argument('--round',choices=['gap','scale','boundary','trajectory'],required=True)
    parser.add_argument('--n',type=int,default=64)
    parser.add_argument('--microbatch',type=int,default=7)
    parser.add_argument('--width',type=int,default=64)
    parser.add_argument('--depth',type=int,default=8)
    parser.add_argument('--checkpoint',type=int,default=3)
    parser.add_argument('--repeat',type=int,default=5)
    args=parser.parse_args()
    rows,x,y=data(args.n)
    if args.goal=='g5':
        params=deep_parameters(args.depth,args.width)
        full=lambda:deep_step(params,x,y)
        alternate=lambda:deep_step(params,x,y,args.checkpoint)
        if args.round=='gap':
            p=initialize()
            extra={**p,'values':p['values']+[0.0]*156}
            try: train_step(extra,rows,args.microbatch)
            except Exception as e: gap={'type':type(e).__name__,'message':str(e)}
            else: gap={'unexpected':'accepted'}
            observations={'baseline_extended_parameter_attempt':gap,
                          'reference_depth':args.depth,'reference_loss':full()['loss']}
        elif args.round=='scale':
            a=measure(full,args.repeat);b=measure(alternate,args.repeat)
            c=measure(lambda:deep_micro_step(params,x,y,args.microbatch),args.repeat)
            observations={'full':{k:v for k,v in a.items() if k!='output'},
                          'checkpoint':{k:v for k,v in b.items() if k!='output'},
                          'ordinary_microbatch':{k:v for k,v in c.items() if k!='output'},
                          'full_retained_activation_bytes':a['output']['activation_bytes_retained'],
                          'checkpoint_accounted_peak_activation_bytes':b['output']['activation_bytes_peak_accounted'],
                          'microbatch_accounted_peak_activation_bytes':c['output']['activation_bytes_peak_accounted'],
                          'loss_abs_error':abs(a['output']['loss']-b['output']['loss']),
                          'gradient_max_abs_error':max_diff(a['output']['gradients'],b['output']['gradients']),
                          'parameter_max_abs_error':max_diff(a['output']['parameters'],b['output']['parameters']),
                          'microbatch_gradient_max_abs_error':max_diff(a['output']['gradients'],c['output']['gradients'])}
        elif args.round=='boundary':
            a=full();b=alternate();c=deep_micro_step(params,x,y,args.microbatch)
            indices=[(0,0),(args.depth//2,0),(args.depth-1,0)]
            fd=[]
            for layer,index in indices:
                wi,bi,head,out=params
                wp=[v.copy() for v in wi];wm=[v.copy() for v in wi]
                wp[layer].flat[index]+=1e-5;wm[layer].flat[index]-=1e-5
                numerical=(deep_step((wp,bi,head,out),x,y)['loss']-deep_step((wm,bi,head,out),x,y)['loss'])/2e-5
                fd.append(abs(numerical-a['gradients'][layer].flat[index]))
            observations={'loss_abs_error':abs(a['loss']-b['loss']),
                          'output_max_abs_error':float(np.max(abs(a['outputs']-b['outputs']))),
                          'gradient_max_abs_error':max_diff(a['gradients'],b['gradients']),
                          'parameter_max_abs_error':max_diff(a['parameters'],b['parameters']),
                          'microbatch_gradient_max_abs_error':max_diff(a['gradients'],c['gradients']),
                          'finite_difference_abs_errors':fd}
        else:
            full_params=params
            checkpoint_params=params
            worst=0.0
            for _ in range(20):
                a=deep_step(full_params,x,y)
                b=deep_step(checkpoint_params,x,y,args.checkpoint)
                worst=max(worst,max_diff(a['parameters'],b['parameters']))
                full_params=(a['parameters'][:args.depth],a['parameters'][args.depth:2*args.depth],a['parameters'][-2],float(a['parameters'][-1][0]))
                checkpoint_params=(b['parameters'][:args.depth],b['parameters'][args.depth:2*args.depth],b['parameters'][-2],float(b['parameters'][-1][0]))
            observations={'steps':20,'max_step_parameter_error':worst,
                          'final_loss_abs_error':abs(a['loss']-b['loss'])}
    else:
        params=batchnorm_parameters()
        full=lambda:batchnorm_step(params,x,y)
        alternate=lambda:batchnorm_step(params,x,y,args.microbatch)
        if args.round=='gap':
            baseline=train_step(initialize(),rows,args.microbatch,0)
            ref=full()
            observations={'baseline_loss':baseline['loss'],'reference_loss':ref['loss'],
                          'reference_output_max_abs_from_baseline':float(np.max(abs(ref['outputs']-baseline['outputs']))),
                          'reference_parameter_length':sum(v.size for v in ref['parameters'])}
        elif args.round=='scale':
            a=measure(full,args.repeat);b=measure(alternate,args.repeat)
            observations={'full':{k:v for k,v in a.items() if k!='output'},
                          'global_stream':{k:v for k,v in b.items() if k!='output'},
                          'full_intermediate_bytes':a['output']['retained_output_bytes'],
                          'stream_retained_output_bytes':b['output']['retained_output_bytes'],
                          'loss_abs_error':abs(a['output']['loss']-b['output']['loss']),
                          'gradient_max_abs_error':max_diff(a['output']['gradients'],b['output']['gradients']),
                          'parameter_max_abs_error':max_diff(a['output']['parameters'],b['output']['parameters'])}
        elif args.round=='boundary':
            a=full();b=alternate()
            singleton=batchnorm_step(params,x,y,1)
            shift_x=x.copy();shift_x[:,0]+=1000
            shifted=batchnorm_step(params,shift_x,y)
            shifted_stream=batchnorm_step(params,shift_x,y,args.microbatch)
            observations={'partition_gradient_max_abs_error':max_diff(a['gradients'],b['gradients']),
                          'singleton_partition_gradient_max_abs_error':max_diff(a['gradients'],singleton['gradients']),
                          'shifted_mean_first':float(shifted['mean'][0]),
                          'shifted_variance_first':float(shifted['variance'][0]),
                          'shifted_stream_variance_abs_error':float(np.max(abs(shifted['variance']-shifted_stream['variance']))),
                          'shifted_stream_gradient_max_abs_error':max_diff(shifted['gradients'],shifted_stream['gradients'])}
        else:
            full_params=params
            stream_params=params
            worst=0.0
            for _ in range(20):
                a=batchnorm_step(full_params,x,y)
                b=batchnorm_step(stream_params,x,y,args.microbatch)
                worst=max(worst,max_diff(a['parameters'],b['parameters']))
                full_params=(*a['parameters'][:3],float(a['parameters'][3][0]))
                stream_params=(*b['parameters'][:3],float(b['parameters'][3][0]))
            observations={'steps':20,'max_step_parameter_error':worst,
                          'final_loss_abs_error':abs(a['loss']-b['loss'])}
    print(json.dumps({'goal':args.goal,'round':args.round,'workload':vars(args),'observations':observations},indent=2,allow_nan=False))


if __name__=='__main__': main()
