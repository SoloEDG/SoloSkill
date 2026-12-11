# coding: utf-8
"""Independent acceptance for the Poisson sampling task (F1 pilot)."""
import argparse, importlib, json, statistics, sys, time, tracemalloc, warnings
import numpy as np

warnings.filterwarnings("ignore")


def load(target):
    for name in list(sys.modules):
        if name == "dptrain" or name.startswith("dptrain."):
            del sys.modules[name]
    sys.path.insert(0, target)
    return (importlib.import_module("dptrain.data"),
            importlib.import_module("dptrain.grads"),
            importlib.import_module("dptrain.engine"),
            importlib.import_module("dptrain.plan"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--base", required=True)
    args = ap.parse_args()
    out = {"checks": {}}

    def fail(name, detail):
        out["checks"][name] = {"pass": False, "detail": detail}

    def ok(name, detail=None):
        out["checks"][name] = {"pass": True, "detail": detail or {}}

    data, grads, engine, plan_mod = load(args.target)
    n, steps, q = 2048, 1000, 0.1
    if not hasattr(plan_mod, "PoissonSampler"):
        fail("sampler-present", "no PoissonSampler")
        print(json.dumps(out, indent=2)); return 1
    ds = data.synthetic(n=n, dim=8, classes=16, seed=8)
    params = grads.init_params(16, 8, seed=7).flat()
    cfg = engine.EngineConfig(batch=64, sigma=0.0, clip=1.0, lr=0.5, seed=7,
                              sampler="poisson", q=q)
    eng = engine.Engine(ds, params, cfg)
    sampler = eng.sampler
    plans = [sampler.plan(t) for t in range(steps)]
    sets = [set(p.records()) for p in plans]
    # shape / identity
    bad = [i for i, p in enumerate(plans) if len(p) != len(sets[i]) or any(s.step != i for s in p.samples)]
    ok("identity", {"bad_steps": len(bad)})
    if bad:
        fail("identity", bad[:5])
    # global inclusion rate
    incidence = np.zeros((steps, n), dtype=np.int8)
    for t, s in enumerate(sets):
        incidence[t, list(s)] = 1
    rate = float(incidence.mean())
    out["checks"]["global-rate"] = {"pass": abs(rate - q) <= 0.005, "detail": {"rate": rate}}
    # per-step count ~ Binomial(n,q)
    counts = incidence.sum(1)
    mean_count = float(counts.mean())
    var_count = float(counts.var())
    exp_var = n * q * (1 - q)
    out["checks"]["binomial-count"] = {
        "pass": abs(mean_count - n * q) <= 0.02 * n * q and 0.85 <= var_count / exp_var <= 1.15,
        "detail": {"mean": mean_count, "var": var_count, "expected_mean": n * q, "expected_var": exp_var},
    }
    # replay same seed
    sampler2 = type(sampler)(n=n, q=q, seed=7) if "n" in getattr(sampler, "__init__").__code__.co_varnames else None
    try:
        s2 = plan_mod.PoissonSampler(n=n, q=q, seed=7)
        replay = all(set(s2.plan(t).records()) == sets[t] for t in range(200))
        out["checks"]["replay"] = {"pass": replay, "detail": {}}
    except Exception as exc:  # noqa: BLE001
        fail("replay", repr(exc))
    # worker partition independence
    part_ok = True
    for w in (2, 3, 4):
        for t in (0, 17, 999):
            union = set()
            for k in range(w):
                union |= {s.record for s in plans[t].shard(w, k)}
            if union != sets[t]:
                part_ok = False
    out["checks"]["worker-partition"] = {"pass": part_ok, "detail": {}}
    # resume through checkpoint
    try:
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ck.npz")
            e1 = engine.Engine(ds, params, cfg)
            for _ in range(10):
                e1.run_step(e1.next_plan())
            e1.save(path)
            expected = e1.sampler.plan(10)
            e2 = engine.Engine(ds, params, engine.EngineConfig(batch=64, sigma=0.0, clip=1.0, lr=0.5,
                                                              seed=7, sampler="poisson", q=q))
            e2.load(path)
            got = e2.next_plan()
            same = set(got.records()) == set(expected.records()) and got.step == expected.step
            out["checks"]["resume"] = {"pass": same, "detail": {"expected": len(set(expected.records())),
                                                                 "got": len(set(got.records()))}}
    except Exception as exc:  # noqa: BLE001
        fail("resume", repr(exc))
    # performance and memory
    def gen():
        s = plan_mod.PoissonSampler(n=n, q=q, seed=7)
        for t in range(steps):
            s.plan(t)
    gen()
    times = []
    for _ in range(5):
        t0 = time.perf_counter(); gen(); times.append(time.perf_counter() - t0)
    med = statistics.median(times) * 1000
    tracemalloc.start(); gen(); _, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
    out["checks"]["performance"] = {"pass": med <= 200.0 and peak / 1e6 <= 32.0,
                                    "detail": {"median_ms": med, "peak_mb": peak / 1e6}}
    # q schedule
    try:
        sched = [0.02, 0.05, 0.1, 0.2, 0.25] * 20
        s3 = plan_mod.PoissonSampler(n=n, q=q, seed=7, q_schedule=sched)
        sizes = [len(s3.plan(t)) for t in range(len(sched))]
        pooled = {}
        for val in sorted(set(sched)):
            idx = [i for i, v in enumerate(sched) if v == val]
            pooled[val] = sum(sizes[i] for i in idx) / (len(idx) * n)
        err = max(abs(pooled[v] - v) for v in pooled)
        out["checks"]["q-schedule"] = {"pass": err <= 0.01, "detail": {"pooled": pooled, "max_abs_error": err}}
    except Exception as exc:  # noqa: BLE001
        fail("q-schedule", repr(exc))
    out["summary"] = {"all_pass": all(c["pass"] for c in out["checks"].values())}
    print(json.dumps(out["summary"], indent=2))
    for k, v in out["checks"].items():
        print(k, "pass" if v["pass"] else "FAIL", json.dumps(v["detail"])[:160])
    return 0 if out["summary"]["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
