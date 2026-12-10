import math

def exposure_report(grid, observations, causes):
    compiled=grid.compile(observations)
    interval_count = sum(o.last_clear is not None for o, _, _ in compiled)
    if interval_count:
        return dict(exposure=None, events=None, rate_mle=None,
                    subjects=len(compiled), interval_events=interval_count,
                    censored=sum(o.cause == 0 and o.last_clear is None for o, _, _ in compiled),
                    note='Interval event times are latent; exact exposure MLE is unavailable.')
    exposures=[math.fsum(o.weight*dt[b] for o,dt,_ in compiled) for b in range(len(grid.ends))]
    events=[[math.fsum(o.weight for o,_,eb in compiled if eb==b and o.cause==c+1) for c in range(causes)] for b in range(len(grid.ends))]
    mle=[[n/e if e else None for n in ns] for e,ns in zip(exposures,events)]
    return dict(exposure=exposures,events=events,rate_mle=mle,subjects=len(compiled),censored=sum(o.cause==0 for o,_,_ in compiled))
