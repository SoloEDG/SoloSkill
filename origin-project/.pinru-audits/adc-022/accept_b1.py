# coding: utf-8
"""Independent acceptance for the logical-step weighting bugfix (pilot B1)."""
import argparse, importlib, json, os, statistics, sys, time, tracemalloc, warnings
import numpy as np

warnings.filterwarnings("ignore")


def load(target):
    for name in list(sys.modules):
        if name == "dptrain" or name.startswith("dptrain."):
            del sys.modules[name]
    sys.path.insert(0, target)
    data = importlib.import_module("dptrain.data")
    grads = importlib.import_module("dptrain.grads")
    engine = importlib.import_module("dptrain.engine")
    reference = importlib.import_module("dptrain.reference")
    return data, grads, engine, reference


def measure(target, chunk, workers, steps=4, timed_steps=12):
    data, grads, engine, reference = load(target)
    ds = data.synthetic(n=512, dim=8, classes=16, seed=8)
    params = grads.init_params(16, 8, seed=7).flat()
    cfg = engine.EngineConfig(batch=64, sigma=0.0, clip=1.0, lr=0.5, seed=7,
                              chunk_size=chunk, workers=workers)
    eng = engine.Engine(ds, params, cfg)
    updates, grads_out, plans = [], [], []
    refs = []
    for _ in range(steps):
        plan = eng.next_plan()
        p_before = eng.optimizer.params.copy()
        res = eng.run_step(plan)
        updates.append(res.update.copy())
        grads_out.append(res.grad.copy())
        refs.append(reference.dense_clipped_mean(plan, p_before, ds, 1.0, 16, 8))
    # timing
    eng2 = engine.Engine(ds, params, cfg)
    times = []
    for _ in range(timed_steps):
        plan = eng2.next_plan()
        t = time.perf_counter()
        eng2.run_step(plan)
        times.append(time.perf_counter() - t)
    tracemalloc.start()
    eng3 = engine.Engine(ds, params, cfg)
    for _ in range(2):
        eng3.run_step(eng3.next_plan())
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {
        "updates": [u.tolist() for u in updates],
        "grads": [g.tolist() for g in grads_out],
        "refs": [r.tolist() for r in refs],
        "median_ms": statistics.median(times) * 1000.0,
        "peak_mb": peak / 1e6,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--base", required=True)
    args = ap.parse_args()
    result = {}
    for chunk in (1, 3, 7):
        for workers in (1, 2, 3, 4):
            key = "chunk%d_w%d" % (chunk, workers)
            try:
                got = measure(args.target, chunk, workers)
                base = measure(args.base, chunk, workers)
                ref_err = max(float(np.max(np.abs(np.array(g) - np.array(r)))) for g, r in zip(got["grads"], got["refs"]))
                result[key] = {
                    "ref_max_abs_err": ref_err,
                    "time_ratio": got["median_ms"] / base["median_ms"],
                    "peak_mb": got["peak_mb"],
                    "pass": ref_err <= 1e-12 and got["median_ms"] <= 1.5 * base["median_ms"] and got["peak_mb"] <= 16.0,
                }
            except Exception as exc:  # noqa: BLE001
                result[key] = {"error": repr(exc), "pass": False}
    # cross-configuration equality against the same semantic reference (chunk1/w1 as canonical)
    result["all"] = {k: v for k, v in result.items()}
    worst = max((v.get("ref_max_abs_err", 1e9) for k, v in result.items() if isinstance(v, dict) and "ref_max_abs_err" in v), default=1e9)
    result["summary"] = {
        "worst_reference_error": worst,
        "all_pass": all(v.get("pass", False) for k, v in result.items() if isinstance(v, dict) and "pass" in v),
    }
    print(json.dumps(result["summary"], indent=2))
    for k, v in result.items():
        if isinstance(v, dict) and "pass" in v:
            print(k, "err=%.3e ratio=%.2f peak=%.1fMB pass=%s" % (
                v.get("ref_max_abs_err", 9e9), v.get("time_ratio", 9e9), v.get("peak_mb", 9e9), v["pass"]))
    return 0 if result["summary"]["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
