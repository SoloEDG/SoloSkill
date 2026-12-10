"""Independent 45-digit numerical Gamma integration, verification only.

Gauss-Legendre quadrature integrates a log-frailty variable centered at its
mode. No Gamma functions or production likelihood/prediction code are used.
"""
from decimal import Decimal as D, localcontext
from functools import lru_cache
import math


@lru_cache(None)
def nodes(n):
    with localcontext() as ctx:
        ctx.prec = 45
        result = []
        for i in range(1, n+1):
            x = D(str(math.cos(math.pi*(i-.25)/(n+.5))))
            for _ in range(30):
                p0, p1 = D(1), x
                for j in range(2, n+1):
                    p0, p1 = p1, ((2*j-1)*x*p1-(j-1)*p0)/j
                derivative = n*(x*p1-p0)/(x*x-1)
                step = p1/derivative
                x -= step
                if abs(step) < D('1e-42'):
                    break
            result.append((x, 2/((1-x*x)*derivative*derivative)))
        return tuple(result)


@lru_cache(None)
def log_integral_shape(shape, order=24):
    with localcontext() as ctx:
        ctx.prec = 45
        scale = 1/shape.sqrt()
        value = D(0)
        # At shape >= .5, discarded tails are below 1e-36.
        for left in range(-120, 20):
            center = D(left)+D('.5')
            for x, w in nodes(order):
                z = (center+x/2)*scale
                value += w/2*(shape*(z-z.exp()+1)).exp()
        return value.ln()+scale.ln()


def log_moment(theta, events, hazard, order=24):
    shape = 1/theta+events
    rate = 1/theta+hazard
    return shape*((shape/rate).ln()-1)+log_integral_shape(shape, order)


def exposures(ends, entry, exit):
    left = D(0)
    result = []
    for end in ends:
        right = D(str(end))
        result.append(max(D(0), min(exit, right)-max(entry, left)))
        left = right
    return result


def nll(groups, ends, logs, theta, order=24):
    with localcontext() as ctx:
        ctx.prec = 45
        theta = D(str(theta))
        logs = [[D(str(v)) for v in row] for row in logs]
        totals = [sum(v.exp() for v in row) for row in logs]
        loss = D(0)
        for rows in groups:
            a, total, events, event_logs = D(0), D(0), 0, D(0)
            for o in rows:
                a += sum(x*y for x,y in zip(exposures(ends,D(0),D(str(o.entry))),totals))
                total += sum(x*y for x,y in zip(exposures(ends,D(0),D(str(o.exit))),totals))
                if o.cause:
                    events += 1
                    b = next(i for i,end in enumerate(ends) if o.exit <= end)
                    event_logs += logs[b][o.cause-1]
            loss += log_moment(theta,0,a,order)-log_moment(theta,events,total,order)-event_logs
        return +loss


def prediction(rows, ends, logs, theta, target, cutoff, stop):
    with localcontext() as ctx:
        ctx.prec = 45
        theta = D(str(theta))
        rates = [[D(str(x)).exp() for x in row] for row in logs]
        totals = list(map(sum,rates))
        hazard, events = D(0), 0
        for o in rows:
            # Raw-record implementation, independent of evidence builder.
            until = min(o.exit, cutoff)
            hazard += sum(x*y for x,y in zip(exposures(ends,D(0),D(str(until))),totals))
            events += int(o.cause != 0 and o.exit <= cutoff)
        normalizer = log_moment(theta,events,hazard)
        survival, incidence = D(1), [D(0)]*len(rates[0])
        for dt, row, total in zip(exposures(ends,D(str(cutoff)),D(str(stop))),rates,totals):
            hazard += dt*total
            next_survival = (log_moment(theta,events,hazard)-normalizer).exp()
            for c, rate in enumerate(row):
                incidence[c] += (survival-next_survival)*rate/total
            survival = next_survival
        return survival, incidence
