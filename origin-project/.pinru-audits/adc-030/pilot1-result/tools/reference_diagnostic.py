"""Independent scalar full-matrix oracle. No pt.exact/acceptance/exchange helpers."""
import itertools
import math


def scalar_kernel(model, betas, proposal, mixtures, phases):
    n = len(model.base)
    states = tuple(itertools.product(range(n), repeat=len(betas)))
    index = {s: i for i, s in enumerate(states)}
    weights, logs, locals_ = [], [], []
    def accept(new, old, ratio=1):
        if new == -math.inf: return 0.0
        if old == -math.inf: return 1.0
        return min(1.0, math.exp(min(0.0, new-old+math.log(ratio))))
    def q(x, y, mix):
        return (proposal.hold * (x == y) + (1-proposal.hold) *
            (mix/n + (1-mix) * (proposal.clockwise * (y == (x+1)%n) +
                (1-proposal.clockwise) * (y == (x-1)%n))))
    for beta, mix in zip(betas, mixtures):
        log = [(math.log(p) if p else -math.inf) +
               (0 if beta == 0 else (4*beta*math.log(b) if b else -math.inf))
               for p, b in zip(model.prior, model.base)]
        logs.append(log)
        unnorm = [math.exp(x-max(log)) for x in log]
        total = math.fsum(unnorm)
        weights.append([x/total for x in unnorm])
        local = []
        for x in range(n):
            row = [0.0]*n
            for y in range(n):
                forward = q(x, y, mix)
                a = accept(log[y], log[x], q(y, x, mix)/forward)
                row[y] += forward*a
                row[x] += forward*(1-a)
            local.append(row)
        locals_.append(local)
    target = tuple(math.prod(weights[i][x] for i, x in enumerate(s)) for s in states)
    matrices = []
    for phase in phases:
        matrix = []
        for before in states:
            row = [math.prod(locals_[i][x][after[i]] for i,x in enumerate(before)) for after in states]
            for a in range(phase, len(betas)-1, 2):
                b = a+1
                updated = [0.0]*len(states)
                for j, s in enumerate(states):
                    sw = list(s);sw[a],sw[b]=sw[b],sw[a];sw=tuple(sw)
                    old = logs[a][s[a]] + logs[b][s[b]]
                    new = logs[a][s[b]] + logs[b][s[a]]
                    probability = accept(new, old)
                    updated[j] += row[j]*(1-probability)
                    updated[index[sw]] += row[j]*probability
                row = updated
            matrix.append(tuple(row))
        matrices.append(tuple(matrix))
    matrix = matrices[0]
    if len(matrices)>1:
        # Full dense composition shared only at the arithmetic primitive level.
        # Each individual phase above is independently enumerated elementwise.
        import numpy as np
        matrix = np.asarray(matrix)
        for other in matrices[1:]: matrix = matrix @ np.asarray(other)
    return states, target, matrix


def scalar_audit(target, matrix):
    n = len(target)
    rows = [abs(math.fsum(row)-1) for row in matrix]
    incoming = [math.fsum(target[i]*matrix[i][j] for i in range(n)) for j in range(n)]
    errors = [incoming[j]-target[j] for j in range(n)]
    i = max(range(n), key=lambda i: rows[i])
    j = max(range(n), key=lambda j: abs(errors[j]))
    invalid = next(({"origin": a, "destination": b, "value": float(x)} for a,row in enumerate(matrix) for b,x in enumerate(row) if not math.isfinite(x) or not 0<=x<=1), None)
    balance = max(abs(target[a]*matrix[a][b]-target[b]*matrix[b][a]) for a in range(n) for b in range(n))
    return {"row_error": rows[i], "stationarity_error": abs(errors[j]), "stationarity_residuals": tuple(float(x) for x in errors), "balance_error": balance,
        "row_witness": {"origin": i, "sum": math.fsum(matrix[i])},
        "stationarity_witness": {"destination": j, "target": target[j], "incoming": incoming[j], "residual": errors[j]},
        "invalid_transition": invalid,
        "passed": invalid is None and rows[i]<=1e-12 and abs(errors[j])<=1e-12}


def reference_diagnose(sampler, phases):
    states, target, matrix = scalar_kernel(sampler.model, sampler.betas, sampler.proposal, sampler.warmup.frozen.mixtures, phases)
    result = scalar_audit(target, matrix)
    result["row_witness"]["state"] = states[result["row_witness"]["origin"]]
    result["stationarity_witness"]["state"] = states[result["stationarity_witness"]["destination"]]
    result["states"] = states
    result["scope"] = {"model_id": sampler.model.identity, "prior": sampler.model.prior, "base": sampler.model.base,
        "betas": sampler.betas, "proposal": {"clockwise":sampler.proposal.clockwise,"hold":sampler.proposal.hold},
        "mixtures": sampler.warmup.frozen.mixtures, "frozen_at_step": sampler.warmup.frozen.at_step,
        "phases": phases, "exchange_pairs":tuple(tuple((a,a+1) for a in range(p,len(sampler.betas)-1,2)) for p in phases),
        "order":"slot local sweep then phase exchanges", "observation":"after exchanges", "joint_states":len(states), "tolerance":1e-12}
    return result
