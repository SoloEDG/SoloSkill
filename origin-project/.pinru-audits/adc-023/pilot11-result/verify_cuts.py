"""Quantitative last-step invariance, all legal cuts of eight fixed-seed episodes."""
import json
from arl.model import Policy
from arl.sampling import Actor
from arl.learner import evaluate

p = Policy()
summary = []
max_error = 0.0
for actor_id in range(8):
    reference_actor = Actor(actor_id)
    full = reference_actor.sample(p, 100)
    reference = evaluate(p, full).targets[-1]
    n = len(full.rows)
    for mask in range(1 << (n - 1)):
        actor = Actor(actor_id)
        ends = [k for k in range(1, n) if mask & (1 << (k - 1))] + [n]
        collected, start = [], 0
        for end in ends:
            f = actor.sample(p, end - start)
            collected.extend(f.rows)
            start = end
        assert tuple(collected) == full.rows
        error = abs(evaluate(p, f).targets[-1] - reference)
        max_error = max(max_error, error)
        assert error <= 1e-12
    summary.append(dict(actor=actor_id, length=n, partitions=1 << (n - 1),
                        terminated=full.rows[-1].terminated, truncated=full.rows[-1].truncated))
print(json.dumps(dict(episodes=summary, partitions=sum(r["partitions"] for r in summary),
                     max_absolute_error=max_error, tolerance=1e-12), indent=2))
