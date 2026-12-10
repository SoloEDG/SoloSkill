"""Complete-group Gamma frailty, conditional on joint delayed entry.

A is all roster members' exposure from zero to entry, B their observed
post-entry exposure, and D their (non-censoring) event count. The likelihood
is E[V**D exp(-V*(A+B))] / E[exp(-V*A)] times event intensities.
"""
from dataclasses import dataclass
from bisect import bisect_left
from concurrent.futures import ProcessPoolExecutor
import math

from .observations import Observation


@dataclass(frozen=True)
class GroupBatch:
    groups: tuple
    rejected: tuple


def assemble(shards, causes):
    """Merge raw shard records before selection; never discard conflict evidence.

    Identities are (group, member). Only the greatest revision participates;
    unequal copies at that revision quarantine the group. Rosters are sets.
    """
    by_group = {}
    for shard in shards:
        for row in shard:
            o = Observation.parse(row if isinstance(row, dict) else vars(row), causes)
            if o.group is None:
                raise ValueError('group identity and complete roster required')
            by_group.setdefault(o.group, {}).setdefault(o.id, []).append(o)
    complete, rejected = [], []
    for group, members in sorted(by_group.items()):
        chosen, reason = [], None
        for member, copies in sorted(members.items()):
            revision = max(o.revision for o in copies)
            latest = [o for o in copies if o.revision == revision]
            if any(o != latest[0] for o in latest[1:]):
                reason = 'revision conflict'
            chosen.append(latest[0])
        roster = chosen[0].roster
        if any(o.roster != roster for o in chosen):
            reason = reason or 'roster conflict'
        if set(members) != set(roster):
            reason = reason or 'incomplete roster'
        if reason:
            rejected.append((group, reason))
        else:
            complete.append((group, tuple(chosen)))
    return GroupBatch(tuple(complete), tuple(rejected))


class GroupCohort:
    """Streaming owner retaining conflict evidence across publish calls."""
    def __init__(self, causes):
        self.causes = causes
        self._records = []

    def publish(self, rows):
        parsed = [Observation.parse(r, self.causes) for r in rows]
        if any(o.group is None for o in parsed):
            raise ValueError('group identity required')
        self._records.extend(parsed)

    def snapshot(self):
        # Raw records must travel to the global assembler, including conflicts.
        return tuple(self._records)

    def groups(self):
        return assemble((self.snapshot(),), self.causes)


@dataclass(frozen=True)
class CompiledGroup:
    group: str
    identities: tuple
    selection: tuple
    observed: tuple
    events: tuple


def compile_groups(grid, batch, causes):
    result = []
    for group, members in batch.groups:
        pre, post, events = [], [], []
        for o in members:
            if o.weight != 1:
                raise ValueError('group likelihood requires unit member weights')
            pre.append(grid.duration(0, o.entry) if o.entry else (0.,)*len(grid.ends))
            post.append(grid.duration(o.entry, o.exit))
            if o.cause:
                events.append((bisect_left(grid.ends, o.exit), o.cause-1))
        result.append(CompiledGroup(group, tuple(o.id for o in members),
                                    tuple(map(math.fsum, zip(*pre))),
                                    tuple(map(math.fsum, zip(*post))), tuple(events)))
    return tuple(result)


def _rates(log_rates):
    if not log_rates or not log_rates[0] or any(len(r) != len(log_rates[0]) for r in log_rates):
        raise ValueError('rate shape')
    rates = tuple(tuple(math.exp(x) for x in row) for row in log_rates)
    if any(not math.isfinite(x) or x <= 0 for row in rates for x in row):
        raise ValueError('unrepresentable rates')
    return rates, tuple(map(math.fsum, rates))


def _theta(theta):
    if not math.isfinite(theta) or not 1e-6 <= theta <= 2:
        raise ValueError('theta must be in [1e-6, 2]')


def _q(x):
    """(x/(1+x)-log1p(x))/x**2 without small-x cancellation."""
    if x < .01:
        return math.fsum(((-1.)**(n+1))*(n-1)/n*x**(n-2) for n in range(2, 12))
    return (x/(1+x)-math.log1p(x))/(x*x)


@dataclass(frozen=True)
class GroupContribution:
    loss: float
    gradient: tuple
    theta_gradient: float
    mass: int
    groups: tuple
    identities: tuple


def evaluate_groups(compiled, log_rates, theta, gradient=True):
    """Summed marginal NLL; mass is the number of complete groups.

    gradient=False computes only the likelihood, on already compiled data.
    Both gradients are of the sum, with theta differentiated directly.
    """
    _theta(theta)
    rates, totals = _rates(log_rates)
    j, k = len(rates), len(rates[0])
    losses, theta_parts = [], []
    parts = [[[] for _ in range(k)] for _ in range(j)] if gradient else None
    for g in compiled:
        if len(g.selection) != j or len(g.observed) != j:
            raise ValueError('grid mismatch')
        a = math.fsum(x*y for x, y in zip(g.selection, totals))
        b = math.fsum(x*y for x, y in zip(g.observed, totals))
        d = len(g.events)
        u, v = 1+theta*a, 1+theta*(a+b)
        r = theta*b/u
        losses.append(math.fsum((math.log1p(r)/theta,
                                d*math.log1p(theta*(a+b)),
                                -math.fsum(math.log1p(theta*l) for l in range(d)),
                                -math.fsum(log_rates[t][c] for t, c in g.events))))
        if gradient:
            post_factor = (1+theta*d)/v
            pre_factor = theta*(d-b/u)/v
            counts = {}
            for event in g.events:
                counts[event] = counts.get(event, 0)+1
            for t in range(j):
                exposure = post_factor*g.observed[t]+pre_factor*g.selection[t]
                for c in range(k):
                    parts[t][c].append(rates[t][c]*exposure-counts.get((t,c), 0))
            theta_parts.append(math.fsum((_q(r)*(b/u)**2-a*b/(u*v),
                                         d*(a+b)/v,
                                         -math.fsum(l/(1+theta*l) for l in range(d)))))
    return GroupContribution(math.fsum(losses),
                             tuple(tuple(math.fsum(p) for p in row) for row in parts) if gradient else (),
                             math.fsum(theta_parts) if gradient else None,
                             len(compiled), tuple(g.group for g in compiled),
                             tuple((g.group, i) for g in compiled for i in g.identities))


def _read_shard(args):
    rows, causes = args
    return tuple(Observation.parse(r if isinstance(r, dict) else vars(r), causes) for r in rows)


def _group_result(args):
    g, log_rates, theta = args
    return evaluate_groups((g,), log_rates, theta)


def train_group_step(state, grid, shards, workers=1, lr=.01, momentum=.8):
    """Read actual process shards, globally assemble, then update once in parent.

    Reduction order is sorted group identity, regardless of shard allocation.
    The existing momentum rule applies to rates and theta (projected to bounds).
    """
    from .training import FrailtyState
    if not isinstance(state, FrailtyState):
        raise ValueError('FrailtyState required')
    if len(state.log_rates) != len(grid.ends):
        raise ValueError('model/grid shape')
    if type(workers) is not int or workers < 1 or not math.isfinite(lr) or lr <= 0 or not 0 <= momentum < 1:
        raise ValueError('optimizer configuration')
    shards = tuple(tuple(s) for s in shards)
    args = [(s, len(state.log_rates[0])) for s in shards]
    if workers == 1:
        parsed = list(map(_read_shard, args))
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            parsed = list(pool.map(_read_shard, args))
    batch = assemble(parsed, len(state.log_rates[0]))
    compiled = compile_groups(grid, batch, len(state.log_rates[0]))
    report = dict(groups=tuple(g.group for g in compiled), rejected=batch.rejected,
                  mass=len(compiled), subjects=sum(len(g.identities) for g in compiled),
                  source=state.fingerprint, selection='all roster members survive to their entries')
    if not compiled:
        report.update(loss=None, theta_gradient=None)
        return state, report
    args = [(g, state.log_rates, state.theta) for g in compiled]
    if workers == 1:
        results = list(map(_group_result, args))
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(_group_result, args))
    mass = len(results)
    grad = tuple(tuple(math.fsum(r.gradient[t][c] for r in results)/mass
                       for c in range(len(row))) for t, row in enumerate(state.log_rates))
    velocity = tuple(tuple(momentum*v+g for v, g in zip(vrow, grow))
                     for vrow, grow in zip(state.velocity, grad))
    log_rates = tuple(tuple(x-lr*v for x, v in zip(row, vrow))
                      for row, vrow in zip(state.log_rates, velocity))
    tg = math.fsum(r.theta_gradient for r in results)/mass
    tv = momentum*state.theta_velocity+tg
    theta = min(2., max(1e-6, state.theta-lr*tv))
    new = FrailtyState(log_rates, velocity, state.step+1, theta, tv)
    report.update(loss=math.fsum(r.loss for r in results)/mass, theta_gradient=tg)
    return new, report


@dataclass(frozen=True)
class PredictionEvidence:
    """Auditable evidence: selection first, then observations capped at cutoff."""
    group: str
    target: str
    cutoff: float
    selection_members: tuple
    known: tuple  # (member, entry, observed_until, known cause, revision)
    selection: tuple
    observed: tuple
    events: int


def prediction_evidence(grid, members, causes, target, cutoff):
    batch = assemble((members,), causes)
    if batch.rejected or len(batch.groups) != 1:
        raise ValueError('prediction requires one complete consistent group')
    group, rows = batch.groups[0]
    by_id = {o.id:o for o in rows}
    if target not in by_id or not math.isfinite(cutoff) or not 0 <= cutoff <= grid.ends[-1]:
        raise ValueError('target or cutoff')
    if any(o.entry > cutoff or o.weight != 1 for o in rows):
        raise ValueError('selection not yet known at cutoff or nonunit weight')
    own = by_id[target]
    if own.exit < cutoff or (own.cause and own.exit <= cutoff):
        raise ValueError('target must be observed event-free through cutoff')
    pre, post, known = [], [], []
    for o in rows:
        end = min(o.exit, cutoff)
        cause = o.cause if o.exit <= cutoff else 0
        pre.append(grid.duration(0, o.entry) if o.entry else (0.,)*len(grid.ends))
        post.append(grid.duration(o.entry, end) if end > o.entry else (0.,)*len(grid.ends))
        known.append((o.id, o.entry, end, cause, o.revision))
    return PredictionEvidence(group, target, cutoff,
                              tuple((o.id, o.entry) for o in rows), tuple(known),
                              tuple(map(math.fsum, zip(*pre))),
                              tuple(map(math.fsum, zip(*post))),
                              sum(bool(r[3]) for r in known))


def predict_group(state, grid, members, target, cutoff, stop):
    """Posterior predictive CIF for a target known event-free at cutoff.

    Includes joint entry selection exactly once, the target's own survival,
    and other members' observations only up to cutoff. No future information.
    Censored peers contribute exposure only through their censoring time.
    """
    if len(state.log_rates) != len(grid.ends):
        raise ValueError('model/grid shape')
    _theta(state.theta)
    rates, totals = _rates(state.log_rates)
    evidence = prediction_evidence(grid, members, len(rates[0]), target, cutoff)
    if not cutoff <= stop <= grid.ends[-1]:
        raise ValueError('prediction horizon')
    duration = grid.duration(cutoff, stop) if stop > cutoff else (0.,)*len(grid.ends)
    exposure = math.fsum((a+b)*t for a,b,t in zip(evidence.selection, evidence.observed, totals))
    # Gamma posterior shape=1/theta+D, rate=1/theta+exposure.
    scaled_rate = 1+state.theta*exposure
    shape = 1/state.theta+evidence.events
    survival = 1.
    incidence = [[] for _ in rates[0]]
    for dt, row, total in zip(duration, rates, totals):
        h = total*dt
        log_ratio = -shape*math.log1p(state.theta*h/scaled_rate)
        mass = survival*(-math.expm1(log_ratio))
        for c, rate in enumerate(row):
            incidence[c].append(mass*rate/total)
        survival *= math.exp(log_ratio)
        scaled_rate += state.theta*h
    return dict(survival=survival, incidence=tuple(map(math.fsum, incidence)),
                evidence=evidence, model=state.fingerprint, start=cutoff, stop=stop)
