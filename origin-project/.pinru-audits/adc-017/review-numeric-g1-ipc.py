"""Test two ordinary time-shard strategies with already-started local owners."""
import json
import multiprocessing as mp
from pathlib import Path
import statistics
import sys
import time

import numpy as np

from runpy import run_path
_probe = run_path(str(Path(__file__).with_name("numeric-probes.py")))
Chain, fixture, lognormal, align = (_probe[name] for name in ("Chain", "fixture", "lognormal", "align"))


def owner(pipe, scores, labels):
    """Only this process can use the frame logits from its owned time range."""
    try:
        chain = Chain(labels, scores.shape[1])
        normal = None
        saved = []
        result = None
        pipe.send("ready")
        while True:
            op, *args = pipe.recv()
            if op == "finish":
                return
            if op == "transfer":
                normal = lognormal(scores)
                pipe.send(chain.transfer(normal))
                continue
            if op == "forward":
                normal = lognormal(scores)
                state, = args
                saved = []
                for row in normal:
                    state = chain.forward(state, row)
                    saved.append(state)
                pipe.send(state)
                continue
            if op == "back":
                after, global_end, incoming = args
                if incoming is not None:
                    saved = []
                    for row in normal:
                        incoming = chain.forward(incoming, row)
                        saved.append(incoming)
                z = np.logaddexp.reduce(global_end + chain.last)
                result = np.zeros_like(scores)
                if np.isfinite(z):
                    for index in reversed(range(len(scores))):
                        weights = np.exp(saved[index] + after - z)
                        result[index] = np.bincount(chain.symbol, weights, minlength=scores.shape[1])
                        after = chain.previous(after, normal[index])
                pipe.send(after)
                continue
            if op == "export":
                pipe.send(result)
                continue
            raise ValueError("unknown test command")
    finally:
        pipe.close()


def benchmark(x, labels, boundaries, repeats):
    context = mp.get_context("spawn")
    terminal = Chain(labels, x.shape[1])
    owners = []
    for start, stop in zip(boundaries, boundaries[1:]):
        parent, child = context.Pipe()
        process = context.Process(target=owner, args=(child, x[start:stop].copy(), labels))
        process.start()
        child.close()
        owners.append((parent, process))
    pipes = [pipe for pipe, _ in owners]
    try:
        for pipe in pipes:
            assert pipe.recv() == "ready"

        def sequential():
            alpha = terminal.first
            for pipe in pipes:
                pipe.send(("forward", alpha))
                alpha = pipe.recv()
            beta = terminal.last
            for pipe in reversed(pipes):
                pipe.send(("back", beta, alpha, None))
                beta = pipe.recv()
            return -float(np.logaddexp.reduce(alpha + terminal.last))

        def operators():
            for pipe in reversed(pipes):
                pipe.send(("transfer",))
            maps = [pipe.recv() for pipe in pipes]
            incoming = []
            alpha = terminal.first
            for local in maps:
                incoming.append(alpha)
                alpha = np.logaddexp.reduce(local + alpha[None,:], axis=1)
            beta = terminal.last
            for pipe, local, left in reversed(list(zip(pipes, maps, incoming))):
                pipe.send(("back", beta, alpha, left))
                beta = np.logaddexp.reduce(local + beta[:,None], axis=0)
            for pipe in pipes:
                pipe.recv()
            return -float(np.logaddexp.reduce(alpha + terminal.last))

        expected = align(x.tolist(), labels, vocab=x.shape[1])
        checks = {}
        for route in (sequential, operators):
            route()
            elapsed = []
            for _ in range(repeats):
                start = time.perf_counter_ns()
                loss = route()
                elapsed.append((time.perf_counter_ns() - start)/1e6)
            for pipe in pipes:
                pipe.send(("export",))
            posterior = np.concatenate([pipe.recv() for pipe in pipes])
            expected_p = np.asarray(expected.posterior)
            error = 0.0 if len(x) == 0 else float(np.max(np.abs(expected_p - posterior)))
            assert (abs(loss-expected.loss) < 1e-9 if expected.feasible else loss == np.inf)
            assert error < 1e-9
            checks[route.__name__] = {"median_ms": statistics.median(elapsed),
                                      "runs_ms": elapsed, "max_posterior_error": error}
        return checks
    finally:
        for pipe, process in owners:
            pipe.send(("finish",))
            process.join(10)
            pipe.close()


if __name__ == "__main__":
    from numpy import array
    x, labels = fixture(192,12,8)
    full = benchmark(x,labels,[0,37,74,111,148,185,192],5)
    tiny = benchmark(array([[0.,3.,0.],[2.,1.,0.],[3.,0.,0.],[0.,3.,0.]]),
                     (1,1),[0,2,2,4],2)
    impossible = benchmark(array([[0.,3.,0.],[2.,1.,0.]]), (1,1), [0,1,2],2)
    print(json.dumps({"resource": full, "empty_shard_and_cross_boundary_repeat": tiny, "impossible": impossible},indent=2))
