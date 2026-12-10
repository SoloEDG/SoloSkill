"""Independent checks of numeric shortcuts and omissions for feature-01/02."""
import hashlib
import json
from pathlib import Path
import os
from runpy import run_path
import tempfile

import numpy as np

DIR = Path(__file__).resolve().parent
PROBE = run_path(str(DIR / 'numeric-probes.py'))
Chain = PROBE["Chain"]
align = PROBE["align"]
fixture = PROBE["fixture"]
lognormal = PROBE["lognormal"]
measure = PROBE["measure"]


def f1():
    x, labels = fixture(384, 24, 48)
    cols = (slice(0,3),slice(3,8),slice(8,48))
    chunks = tuple(x[:,cut].copy() for cut in cols)

    def two_phase(parts):
        peak = np.maximum.reduce([p.max(axis=1, keepdims=True) for p in parts])
        mass = np.add.reduce([np.exp(p-peak).sum(axis=1,keepdims=True) for p in parts])
        return peak, np.log(mass)

    def pair_summary(parts):
        local_peaks = [p.max(axis=1, keepdims=True) for p in parts]
        local_mass = [np.exp(p-peak).sum(axis=1,keepdims=True) for p,peak in zip(parts,local_peaks)]
        peak = np.maximum.reduce(local_peaks)
        mass = np.add.reduce([m*np.exp(old-peak) for m,old in zip(local_mass,local_peaks)])
        return peak, np.log(mass)

    def verification(parts, route):
        peak, logm = route(parts)
        return sum(np.exp((p-peak)-logm).sum(axis=1) for p in parts)

    timing = {}
    for route in (two_phase, pair_summary):
        _, times = measure(lambda:route(chunks))
        timing[route.__name__] = times["median_ns"]/1e6
        assert np.max(np.abs(verification(chunks,route)-1)) < 1e-12
    huge_top = np.array([[1e308,1e308,1e308]]*2)
    huge = (huge_top[:,:1],huge_top[:,1:])
    for route in (two_phase, pair_summary):
        assert np.max(np.abs(verification(huge,route)-1)) < 1e-12
    peak, logm = two_phase(huge)
    rounded_lse = peak + logm
    assert np.all(np.exp(huge_top-rounded_lse).sum(axis=1) == 3.0)
    author_ref = align(x.tolist(), labels)
    bad_offsets = np.arange(len(x))[:,None] * 3.0 + 90.0
    still_ref = align((x-bad_offsets).tolist(), labels)
    recheck_error = float(np.max(np.abs(np.asarray(author_ref.gradient)-still_ref.gradient)))
    assert recheck_error < 1e-12
    print(json.dumps({"feature-01": {"denominator_ms":timing, "huge_tied_peak_invalid_row_mass":3,
                                    "author_re_normalization_false_control_error":recheck_error}}))


def f2():
    """Save the existing numerical state plus a gradient and a contiguous cut."""
    x, labels = fixture(180,29,8)
    cut = 73
    chain = Chain(labels,8)
    saved, last = chain.checkpoint(x,17)
    loss, _, _, _ = chain.posterior(x,saved,last)
    features = np.concatenate((np.ones((len(x),1)),x),axis=1)
    a, frontier = chain.checkpoint(x[:cut],23)
    tail, last = chain.checkpoint(x,13,start_at=cut,snapshot=frontier)
    _, posterior, beta_after_prefix, _ = chain.posterior(x,tail,last,stop=cut)
    grad = np.exp(lognormal(x[cut:]))-posterior[cut:]
    suffix_gradient = np.einsum('ti,tj->ij',grad,features[cut:])
    original = align(x.tolist(),labels)
    expected_grad = np.einsum('ti,tj->ij',np.asarray(original.gradient),features)
    prefix = x[:cut].copy()
    source_hash = hashlib.sha256(prefix.tobytes()).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        retained = tmp/"prefix.npy"
        removed = tmp/"suffix.npy"
        durable = tmp/"segment-checkpoint.npz"
        candidate = tmp/"pending.npz"
        np.save(retained,prefix)
        np.save(removed,x[cut:])
        with candidate.open("wb") as file:
            np.savez(file,cut=cut,beta=beta_after_prefix,last=last,
                     suffix_gradient=suffix_gradient,labels=labels,
                     loss=loss,prefix_sha=source_hash,generation=np.int64(17))
            file.flush()
            os.fsync(file.fileno())
        assert removed.exists() and not durable.exists()
        candidate.replace(durable)
        removed.unlink()
        del tail, posterior, x, frontier, saved, beta_after_prefix, prefix
        assert not removed.exists()
        restore = np.load(durable)
        surviving = np.load(retained)
        assert hashlib.sha256(surviving.tobytes()).hexdigest() == str(restore["prefix_sha"])
        replacement_chain = Chain(tuple(restore["labels"]),8)
        last = restore["last"]
        beta = restore["beta"]
        suffix_gradient = restore["suffix_gradient"]
        def resume(size):
            spans, _ = replacement_chain.checkpoint(surviving,size)
            _, prefix_post, _, _ = replacement_chain.posterior(surviving,spans,last,right=beta)
            row_grad = np.exp(lognormal(surviving))-prefix_post
            surviving_features = np.concatenate((np.ones((len(surviving),1)),surviving),axis=1)
            return suffix_gradient+np.einsum("ti,tj->ij",row_grad,surviving_features)
        recovered, t = measure(lambda:resume(11))
        other = resume(27)
        error = float(np.max(np.abs(recovered-expected_grad)))
        assert error < 1e-9
        assert np.max(np.abs(other-expected_grad)) < 1e-9
        assert abs(float(restore["loss"])-original.loss) < 1e-9
        print(json.dumps({"feature-02":{"cut":int(restore["cut"]),"gradient_max_error":error,
                                        "median_resume_ms":t["median_ns"]/1e6,
                                        "reads_released_source":False,
                                        "probe_does_not_exercise_concurrent_or_replacement_process":True}}))


if __name__ == "__main__":
    f1()
    f2()
