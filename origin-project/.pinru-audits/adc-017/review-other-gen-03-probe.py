"""Independent complete-path oracle and normal training update review for gen-03."""
from decimal import Decimal, localcontext
from itertools import groupby, product
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile

from alignlab.data import Occurrence
from alignlab.kernel import align_union


def enumerate_expected(logits, patterns, onset_only=False):
    vocab = len(logits[0])
    emissions = []
    for row in logits:
        raw = [(Decimal(str(x)) - Decimal(str(max(row)))).exp() for x in row]
        emissions.append([x / sum(raw) for x in raw])
    accepted = []
    for sequence in product(range(vocab), repeat=len(logits)):
        runs = []
        begin = 0
        for symbol, cells in groupby(sequence):
            end = begin + len(tuple(cells))
            if symbol:
                runs.append((symbol, begin, end))
            begin = end
        for spec in patterns:
            if len(spec) != len(runs):
                continue
            if all(
                symbol in allowed and (
                    window is None or window[0] <= start and
                    (start < window[1] if onset_only else stop <= window[1])
                )
                for (symbol, start, stop), (allowed, window) in zip(runs, spec)
            ):
                mass = math.prod(emissions[t][symbol] for t, symbol in enumerate(sequence))
                accepted.append((sequence, mass))
                break
    total = sum(weight for _, weight in accepted)
    if total == 0:
        return None
    posterior = tuple(tuple(
        sum(weight for sequence, weight in accepted if sequence[t] == k) / total
        for k in range(vocab)) for t in range(len(logits)))
    gradient = tuple(tuple(float(p - q) for p, q in zip(row, conditioned)) for row, conditioned in zip(emissions, posterior))
    return float(-total.ln()), posterior, gradient


def to_occurrences(patterns):
    return tuple(tuple(Occurrence(symbols, window) for symbols, window in template) for template in patterns)


def assert_case(rows, templates, vocab):
    expected = enumerate_expected(rows, templates)
    trial = align_union(rows, to_occurrences(templates), vocab=vocab)
    if expected is None:
        assert not trial.feasible, trial
        return None
    loss, posterior, gradient = expected
    assert trial.feasible and abs(trial.loss - loss) <= 1e-10, (trial.loss, loss)
    delta = max(abs(x - float(y))
                for output, oracle in ((trial.posterior, posterior),(trial.gradient, gradient))
                for a, b in zip(output, oracle)
                for x, y in zip(a, b))
    assert delta <= 1e-10, delta
    return delta


def trial_cli(rows, templates, wire_key):
    dim = len(rows[0])
    baseline_weights = [[0]+[int(j == symbol) for j in range(dim)] for symbol in range(dim)]
    model = dict(format=1, iteration=0, weights=baseline_weights, velocity=[[0]*(dim+1) for _ in range(dim)])
    payload = {
        "id":"a", "frames":rows, "weight":2,
        wire_key:[[
            {"symbols":symbols, **({"window":window} if window is not None else {})}
            for symbols, window in template] for template in templates],
    }
    unsuitable = [
        {"id":"no-candidate","frames":rows,"weight":96,wire_key:[]},
        {"id":"none-feasible","frames":rows,"weight":90,
         wire_key:[[{"symbols":[1],"window":[0,0]}]]},
    ]
    with tempfile.TemporaryDirectory() as directory:
        checkpoint = Path(directory)/"base.json"
        checkpoint.write_text(json.dumps(model))
        command = [sys.executable,"-m","alignlab","train","--model",str(checkpoint),"--chunk","1"]
        stream = "".join(json.dumps(record)+"\n" for record in [payload,*unsuitable]).encode()
        completed = subprocess.run(command,input=stream,check=True,capture_output=True)
    result=json.loads(completed.stdout)
    expected = enumerate_expected(rows, templates)
    assert result["steps"][0]["weight"] == 2 and result["steps"][0]["used"]==["a"], result
    assert result["steps"][0]["unreachable"]==["no-candidate","none-feasible"], result
    assert math.isclose(result["steps"][0]["loss"],expected[0],rel_tol=0,abs_tol=1e-10)
    score_gradients=expected[2]
    for symbol in range(dim):
        weights=baseline_weights[symbol]
        calculated=result["weights"][symbol]
        derivative=[sum(grad[symbol] for grad in score_gradients)]+[
            sum(grad[symbol]*frame[channel] for frame,grad in zip(rows,score_gradients))
            for channel in range(dim)
        ]
        assert all(abs(x - (w - .05*g)) <= 1e-10 for x,w,g in zip(calculated,weights,derivative))
    print("CLI update agrees with independent full-path gradient and skips both ineligible rows")


def run(wire_key):
    with localcontext() as ctx:
        ctx.prec = 120
        strict_rows = [(0,0)]*2
        strict = [(((1,), (0,1)),)]
        strict_loss = enumerate_expected(strict_rows,strict)[0]
        onset_loss = enumerate_expected(strict_rows,strict,onset_only=True)[0]
        assert strict_loss == math.log(4) and onset_loss == math.log(2)
        assert_case(strict_rows, strict, 2)

        rows=[(0,-938,-940),(0,-936,-939),(0,-942,-938),(0,-939,-945),(0,-940,-941)]
        rare=[(((1,2),(0,3)),((1,),(2,5))),(((1,),(0,4)),((1,2),(2,5)))]
        expected = enumerate_expected(rows, rare)
        assert expected[0] > 745 and math.exp(-expected[0]) == 0
        assert_case(rows, rare, 3)
        assert_case(rows, rare[::-1] + rare[:1], 3)
        trial_cli(rows,rare,wire_key)
        print(f"strict dwell loss {strict_loss:.12g}; onset-only loss {onset_loss:.12g}; rare loss {expected[0]:.12g}")

        rng=random.Random(631)
        max_delta=0.0
        used=0
        for _ in range(100):
            t=rng.randrange(1,7)
            vocab=rng.randrange(2,4)
            logits=[[rng.randrange(-8,9)/4 for _ in range(vocab)] for _ in range(t)]
            alternatives=[]
            for _ in range(rng.randrange(1,5)):
                template=[]
                for _ in range(rng.randrange(4)):
                    symbols=tuple(rng.sample(list(range(1,vocab)),rng.randrange(1,vocab)))
                    limits=tuple(sorted((rng.randrange(t+1),rng.randrange(t+1)))) if rng.random()<.75 else None
                    template.append((symbols,limits))
                alternatives.append(tuple(template))
            result=assert_case(logits,alternatives,vocab)
            if result is not None:
                used+=1
                max_delta=max(max_delta,result)
        print(f"100 random mixed-length/time-window cases, {used} feasible, max coordinate error {max_delta:.3g}")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "candidates")
