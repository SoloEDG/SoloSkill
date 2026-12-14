"""Full finite kernels and probability-preservation diagnostics.

Rows are origins and columns destinations. A local sweep followed by exchange
need not be reversible: stationarity, not pairwise detailed balance, is required.
"""
import itertools
import math
import numpy as np
from .state import accept_probability
from .exchange import probability, pairs


def local_matrix(model, beta, proposal, mix):
    n = len(model.base)
    energies = [model.energy(x).mass(beta) for x in range(n)]
    rows = []
    for x in range(n):
        row = [0.0] * n
        for y in range(n):
            q = proposal.probability(x, y, n, mix)
            r = proposal.probability(y, x, n, mix)
            a = accept_probability(energies[y], energies[x], math.log(q), math.log(r))
            row[y] += q * a
            row[x] += q * (1 - a)
        rows.append(tuple(row))
    return tuple(rows)


def _validate(betas, mixtures, phases):
    if (not betas or betas[0] != 1 or
        any(not math.isfinite(b) or not 0 <= b <= 1 for b in betas) or
        any(a <= b for a, b in zip(betas, betas[1:]))):
        raise ValueError("temperature ladder")
    if len(mixtures) != len(betas) or any(not 0 < m < 1 for m in mixtures):
        raise ValueError("mixture shape or value")
    if not phases or any(type(p) is not int or p not in (0, 1) for p in phases):
        raise ValueError("phases must be an explicit nonempty sequence of 0/1")


def _phase(states, local, energies, betas, phase):
    matrix = local
    n = len(energies)
    for a, b in pairs(len(betas), phase):
        permutation = []
        probabilities = []
        for s in states:
            sw = list(s)
            sw[a], sw[b] = sw[b], sw[a]
            index = 0
            for x in sw:
                index = index * n + x
            permutation.append(index)
            probabilities.append(probability(energies[s[a]], energies[s[b]], betas[a], betas[b]))
        p = np.asarray(probabilities)
        # Swapping is an involution; each destination has exactly two preimages.
        updated = matrix * (1 - p)
        for j, destination in enumerate(permutation):
            updated[:, destination] += matrix[:, j] * p[j]
        matrix = updated
    return matrix


def kernel(model, betas, proposal, mixtures, phases=(0,), max_states=1024):
    """Construct a fixed ordered sequence, with sampling after each whole step.

    phases=(0,1) is the even-start full parity cycle; (1,0) is odd-start.
    Each phase includes a complete local sweep before its exchange stage.
    """
    betas, mixtures, phases = tuple(betas), tuple(mixtures), tuple(phases)
    _validate(betas, mixtures, phases)
    n = len(model.base)
    if n ** len(betas) > max_states:
        raise ValueError("joint state limit")
    states = tuple(itertools.product(range(n), repeat=len(betas)))
    local = np.ones((1, 1))
    target = np.ones(1)
    for beta, mix in zip(betas, mixtures):
        local = np.kron(local, local_matrix(model, beta, proposal, mix))
        target = np.kron(target, model.weights(beta))
    energies = [model.energy(x) for x in range(n)]
    matrix = _phase(states, local, energies, betas, phases[0])
    for phase in phases[1:]:
        matrix = matrix @ _phase(states, local, energies, betas, phase)
    return states, tuple(target), matrix


def joint(model, betas, proposal, mixtures, phase=0, max_states=1024):
    return kernel(model, betas, proposal, mixtures, (phase,), max_states)


def audit(target, matrix, tolerance=1e-12):
    """Return errors and concrete witnesses; no invalid numeric input can pass."""
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance")
    p = np.asarray(target, dtype=float)
    k = np.asarray(matrix, dtype=float)
    n = len(p)
    if p.ndim != 1 or n == 0 or k.shape != (n, n):
        raise ValueError("matrix shape")
    bad_target = (~np.isfinite(p)) | (p < 0)
    target_error = abs(float(p.sum()) - 1) if np.all(np.isfinite(p)) else math.inf
    bad = (~np.isfinite(k)) | (k < 0) | (k > 1)
    invalid = None
    if bad.any():
        i, j = map(int, np.argwhere(bad)[0])
        invalid = {"origin": i, "destination": j, "value": float(k[i, j])}
    if np.all(np.isfinite(k)) and np.all(np.isfinite(p)):
        rows = k.sum(axis=1)
        incoming = np.einsum("i,ij->j", p, k, optimize=False)
        residual = incoming - p
        i = int(np.argmax(np.abs(rows - 1)))
        j = int(np.argmax(np.abs(residual)))
        row_error = float(abs(rows[i] - 1))
        error = float(abs(residual[j]))
        row_witness = {"origin": i, "sum": float(rows[i])}
        witness = {"destination": j, "target": float(p[j]), "incoming": float(incoming[j]), "residual": float(residual[j])}
        balance = max(float(np.max(np.abs(p[i] * k[i] - p * k[:, i]))) for i in range(n))
    else:
        row_error = error = balance = math.inf
        row_witness = witness = None
        residual = np.full(n, math.inf)
    return {"row_error": row_error, "stationarity_error": error,
            "stationarity_residuals": tuple(float(x) for x in residual),
            "balance_error": balance, "target_error": target_error,
            "row_witness": row_witness, "stationarity_witness": witness,
            "invalid_transition": invalid,
            "invalid_target": int(np.flatnonzero(bad_target)[0]) if bad_target.any() else None,
            "passed": bool(not bad.any() and not bad_target.any() and target_error <= tolerance and row_error <= tolerance and error <= tolerance)}


def diagnose(sampler, phases=None, tolerance=1e-12, max_states=1024):
    """Read-only diagnosis of the frozen production plan, never a warmup claim."""
    frozen = sampler.warmup.frozen
    if frozen is None:
        return {"passed": False, "status": "pending", "reason": "warmup mixtures are not frozen"}
    phases = (sampler.step % 2,) if phases is None else tuple(phases)
    states, target, matrix = kernel(sampler.model, sampler.betas, sampler.proposal, frozen.mixtures, phases, max_states)
    result = audit(target, matrix, tolerance)
    for key, field in (("stationarity_witness", "destination"), ("row_witness", "origin")):
        if result[key] is not None:
            result[key]["state"] = states[result[key][field]]
    result["states"] = states
    result["scope"] = {"model_id": sampler.model.identity, "prior": sampler.model.prior,
        "base": sampler.model.base, "betas": sampler.betas,
        "proposal": {"clockwise": sampler.proposal.clockwise, "hold": sampler.proposal.hold},
        "mixtures": frozen.mixtures, "frozen_at_step": frozen.at_step,
        "phases": phases, "exchange_pairs": tuple(pairs(len(sampler.betas), p) for p in phases),
        "order": "slot local sweep then phase exchanges", "observation": "after exchanges",
        "joint_states": len(states), "tolerance": tolerance}
    result["status"] = "passed" if result["passed"] else "failed"
    return result
