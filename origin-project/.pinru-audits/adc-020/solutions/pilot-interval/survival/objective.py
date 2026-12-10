import math
from dataclasses import dataclass
from .timeline import IntervalExposure

@dataclass(frozen=True)
class Contribution:
    loss: float
    gradient: tuple
    mass: float
    identities: tuple


def _rates(log_rates):
    if not log_rates or not log_rates[0]:
        raise ValueError('rate shape')
    k = len(log_rates[0])
    if any(len(row) != k for row in log_rates):
        raise ValueError('rate shape')
    try:
        rates = tuple(tuple(math.exp(x) for x in row) for row in log_rates)
        totals = tuple(math.fsum(row) for row in rates)
    except (OverflowError, ValueError) as exc:
        raise ValueError('unrepresentable rates') from exc
    if any(not math.isfinite(x) or x <= 0 for row in rates for x in row) or any(not math.isfinite(x) for x in totals):
        raise ValueError('unrepresentable rates')
    peaks = tuple(max(row) for row in log_rates)
    scales = tuple(math.fsum(math.exp(x - peak) for x in row)
                   for row, peak in zip(log_rates, peaks))
    log_totals = tuple(peak + math.log(scale) for peak, scale in zip(peaks, scales))
    shares = tuple(tuple(math.exp(x - peak) / scale for x in row)
                   for row, peak, scale in zip(log_rates, peaks, scales))
    return rates, totals, log_totals, shares


def _interval(o, exposure, log_rates, totals, log_totals):
    """Log integral, conditional on survival at entry; no survival subtraction."""
    before = math.fsum(dt * rate for dt, rate in zip(exposure.before, totals))
    hazard = 0.0
    logs = []
    for b, dt in exposure.pieces:
        x = totals[b] * dt
        # Integral exp(-R*t) dt = dt * phi(R*dt), including underflow of R*dt.
        log_phi = math.log(-math.expm1(-x) / x) if x else 0.0
        log_rate = log_rates[b][o.cause - 1] if o.cause else log_totals[b]
        logs.append(-hazard + log_rate + math.log(dt) + log_phi)
        hazard += x
    peak = max(logs)
    norm = math.fsum(math.exp(v - peak) for v in logs)
    log_integral = peak + math.log(norm)
    loss = before - log_integral
    if not math.isfinite(loss):
        raise ValueError('impossible or unrepresentable event')
    return loss, logs, peak, norm


def _mean_time(rate, dt):
    x = rate * dt
    if x < 1e-3:
        return dt * (0.5 - x / 12 + x**3 / 720 - x**5 / 30240)
    return 1 / rate - (dt / math.expm1(x) if x < 700 else 0.0)


def evaluate(compiled, log_rates, *, gradients=True):
    """Weighted summed NLL and log-rate gradient; gradients=False skips derivatives."""
    rates, totals, log_totals, shares = _rates(log_rates)
    j, k = len(rates), len(rates[0])
    terms, masses, ids = [], [], []
    parts = [[[] for _ in range(k)] for _ in range(j)] if gradients else None
    for o, exposure, event_bin in compiled:
        o.validate(k)
        interval = isinstance(exposure, IntervalExposure)
        before = exposure.before if interval else exposure
        if len(before) != j:
            raise ValueError('grid mismatch')
        if interval:
            loss, logs, peak, norm = _interval(o, exposure, log_rates, totals, log_totals)
            if gradients:
                expected = list(before)
                counts = [0.0] * j
                tail = 0.0
                for (b, dt), v in reversed(tuple(zip(exposure.pieces, logs))):
                    p = math.exp(v - peak) / norm
                    expected[b] += tail * dt + p * _mean_time(totals[b], dt)
                    counts[b] = p
                    tail += p
        else:
            loss = math.fsum(dt * rate for dt, rate in zip(exposure, totals))
            if o.cause:
                loss -= log_rates[event_bin][o.cause - 1]
            if gradients:
                expected = exposure
                counts = [float(b == event_bin and o.cause != 0) for b in range(j)]
        if not math.isfinite(loss):
            raise ValueError('unrepresentable likelihood')
        terms.append(o.weight * loss)
        if gradients:
            for b in range(j):
                for c in range(k):
                    attribution = (float(o.cause == c + 1) if o.cause else
                                   (shares[b][c] if interval else 0.0))
                    parts[b][c].append(o.weight * (expected[b] * rates[b][c] - counts[b] * attribution))
        masses.append(o.weight)
        ids.append(o.id)
    gradient = tuple(tuple(math.fsum(x) for x in row) for row in parts) if gradients else ()
    return Contribution(math.fsum(terms), gradient, math.fsum(masses), tuple(ids))


def likelihood(compiled, log_rates):
    """Pure weighted negative log likelihood on precompiled observations."""
    return evaluate(compiled, log_rates, gradients=False).loss


def event_posterior(compiled_observation, log_rates):
    """P(first event in bin b, cause c | observation, survival at entry)."""
    o, exposure, event_bin = compiled_observation
    rates, totals, log_totals, shares = _rates(log_rates)
    o.validate(len(rates[0]))
    result = [[0.0] * len(rates[0]) for _ in rates]
    if isinstance(exposure, IntervalExposure):
        if len(exposure.before) != len(rates):
            raise ValueError('grid mismatch')
        _, logs, peak, norm = _interval(o, exposure, log_rates, totals, log_totals)
        for (b, _), v in zip(exposure.pieces, logs):
            p = math.exp(v - peak) / norm
            for c in range(len(rates[0])):
                result[b][c] = p * (float(o.cause == c + 1) if o.cause else shares[b][c])
    elif o.cause:
        result[event_bin][o.cause - 1] = 1.0
    return tuple(tuple(row) for row in result)
