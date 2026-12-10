"""Constrained AdaGrad step probes, independent of candidate implementations."""
import json
import math

import numpy as np

from witnesses import timed, Replay, Model, example, train_step
from feedback.training import vector


def protect(step, scales, anchors):
    # Minimize diagonal-metric distance from the unconstrained step.
    unscaled = step*np.sqrt(scales)
    equations = anchors/np.sqrt(scales)
    _,singular,right = np.linalg.svd(equations,full_matrices=False)
    keep = singular > singular[0]*1e-12
    ortho = right[keep]
    coeff = np.einsum("ab,b->a",ortho,unscaled)
    candidate = (unscaled-np.einsum("a,ab->b",coeff,ortho))/np.sqrt(scales)
    return candidate


def main():
    rows = Replay(example()).rows(20)
    model = Model()
    location = vector(rows[0])
    score = lambda:math.fsum(model.weights.get(k,0)*v for k,v in location.items())
    before = score()
    train_step(model,rows,2)
    after = score()
    assert after!=before

    step = np.array([2.,3.,5.])
    metric = np.array([1.,1.,1.])
    rank2 = np.array([[1.,1.,0.],[1.,1.+2**-28,0.]])
    near_gram = rank2@rank2.T
    assert np.linalg.det(near_gram) <= 0
    out = protect(step,metric,rank2)
    assert np.allclose(out,[0,0,5],atol=1e-10)
    rank1 = rank2[:1]
    provisional = protect(step,metric,rank1)
    assert abs(rank2[1]@provisional) > 1e-9

    random = np.random.default_rng(16)
    length = 256
    anchor_count=48
    scale = random.integers(1,17,length).astype("float64")/4
    anchor = random.integers(-10,11,(anchor_count,length)).astype("float64")/8
    gradient = random.integers(-128,129,length).astype("float64")/128
    def compute():
        corrected = protect(gradient,scale,anchor)
        return tuple(corrected)
    result = compute()
    residual=float(np.max(np.abs(np.einsum("ab,b->a",anchor,result))))
    assert residual < 1e-11
    print(json.dumps({"public_unprotected_score":[before,after],
                      "normal_equations_degenerate":float(np.linalg.det(near_gram)),
                      "rank2_update":out.tolist(), "rank1_residual":float(rank2[1]@provisional),
                      "reference_cost":timed(compute),"size":[anchor_count,length],
                      "fast_reference_residual":residual},indent=2))


if __name__=="__main__":
    main()
