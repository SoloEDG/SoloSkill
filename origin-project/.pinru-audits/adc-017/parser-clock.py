"""Candidate references for modular device ticks with uncertain cycle count."""
import argparse
import itertools
import json
import resource
import time

INF = float("inf")


def limits(case):
    period, begin, end, width, residues, gaps, values = case
    rs = [begin % period, *residues, end % period]
    unit = [(lo - (b-a) + period-1, hi - (b-a))
            for (lo, hi), a, b in zip(gaps, rs, rs[1:])]
    return rs, [(lo // period, hi // period) for lo, hi in unit]


def propagate(case, restrictions=()):
    period, begin, end, _, _, _, _ = case
    rs, unit = limits(case)
    low, high = begin // period, begin // period
    edge_constraints = dict(restrictions)
    for i, (start, stop) in enumerate(unit, 1):
        low, high = low + start, high + stop
        if i == len(rs)-1:
            low, high = max(low, end // period), min(high, end // period)
        if i in edge_constraints:
            a, b = edge_constraints[i]
            low, high = max(low, a), min(high, b)
        if low > high or start > stop:
            return False
    return low <= high


def cuts(case):
    """Project the feasible paths onto pairs of cuts, then subtract prefixes."""
    period, begin, end, width, residues, _, values = case
    if not propagate(case):
        return "impossible"
    n = len(values)
    rs, unit = limits(case)
    kfirst, klast = begin // period, end // period
    forward = [(kfirst, kfirst)]
    backward = [(klast, klast)]
    for lo, hi in unit:
        a, b = forward[-1]
        forward.append((a+lo, b+hi))
    for lo, hi in reversed(unit):
        a, b = backward[-1]
        backward.append((a-hi, b-lo))
    backward.reverse()
    marginals = [(max(a,c),min(b,d)) for (a,b),(c,d) in zip(forward,backward)]
    prefix = [0, *itertools.accumulate(values)]

    def positions(boundary):
        least = sum(hi*period+r < boundary for (lo,hi),r in zip(marginals[1:-1], residues))
        most = sum(lo*period+r < boundary for (lo,hi),r in zip(marginals[1:-1], residues))
        return range(least, most+1)

    answer = []
    for a in range(begin, end, width):
        b = min(end, a+width)
        options = set()
        for left in positions(a):
            for right in positions(b):
                if left > right:
                    continue
                constraints = {}
                for cut, boundary in ((left,a),(right,b)):
                    if cut:
                        lo, hi = constraints.get(cut, (kfirst,klast))
                        constraints[cut] = (lo,min(hi,(boundary-1-rs[cut])//period))
                    if cut < n:
                        lo, hi = constraints.get(cut+1,(kfirst,klast))
                        min_k = (boundary-rs[cut+1]+period-1)//period
                        constraints[cut+1] = (max(lo,min_k),hi)
                if propagate(case, constraints.items()):
                    options.add((left != right, prefix[right] - prefix[left]))
        if len(options) != 1:
            return ["ambiguous", a]
        present, total = options.pop()
        if present:
            answer.append((a, total))
    return answer


def paths(case):
    """Evaluate min/max sums and presence through legal tick transitions."""
    period, begin, end, width, residues, _, values = case
    if not propagate(case):
        return "impossible"
    rs, unit = limits(case)
    answer = []
    for a in range(begin, end, width):
        b = min(end, a+width)
        current = {begin // period:(0,0,False,False)}
        for i,(lo,hi) in enumerate(unit,1):
            candidate = {}
            if i == len(rs)-1:
                domain = (end // period,)
            else:
                domain = range((begin+1-rs[i]+period-1)//period,(end-1-rs[i])//period+1)
            for k in domain:
                contains = i < len(rs)-1 and a <= k*period+rs[i] < b
                added = values[i-1] if contains else 0
                previous = [current[j] for j in range(k-hi,k-lo+1) if j in current]
                if previous:
                    candidate[k] = (min(x[0] for x in previous)+added,
                                    max(x[1] for x in previous)+added,
                                    contains or all(x[2] for x in previous),
                                    contains or any(x[3] for x in previous))
            current = candidate
        lo,hi,all_present,any_present = current[end//period]
        if lo != hi or all_present != any_present:
            return ["ambiguous",a]
        if any_present:
            answer.append((a,lo))
    return answer


def parse(chunks):
    """Audit-only ordered single-segment wire."""
    import io
    pending = io.BytesIO()
    start = None
    residues = []
    gaps = []
    values = []
    for chunk in chunks:
        for byte in chunk:
            if byte != 10:
                pending.write(bytes([byte]))
                continue
            item = json.loads(pending.getvalue())
            pending = io.BytesIO()
            if "begin" in item and start is None:
                start = (item["period"], item["begin"], item["width"])
            elif "tick" in item and start is not None:
                residues.append(item["tick"])
                values.append(item["value"])
                gaps.append(tuple(item["gap"]))
            elif "end" in item and start is not None:
                case = (*start[:2], item["end"], start[2], residues,
                        [*gaps,tuple(item["gap"])], values)
                yield case
                residues, gaps, values = [], [], []
                start = None
            else:
                raise ValueError("segment")
    if pending.getvalue() or start is not None:
        raise ValueError("truncated")


def wire(case):
    period, begin, end, width, residues, gaps, values = case
    records = [{"period":period,"begin":begin,"width":width}]
    records.extend(dict(tick=r,gap=g,value=v) for r,g,v in zip(residues,gaps,values))
    records.append({"end":end,"gap":gaps[-1]})
    return b"".join((json.dumps(item)+"\n").encode() for item in records)


def probe():
    harmless = (8,0,28,8,[1,5,7],[(1,2),(1,12),(1,12),(13,13)],[5,0,3])
    mutate = (*harmless[:-1],[5,2,3])
    absent = (8,0,16,8,[3],[(1,15),(1,15)],[0])
    evidence = []
    for case, result in ((harmless,[(0,5),(8,3)]),(mutate,["ambiguous",0]),
                         (absent,["ambiguous",0])):
        data = wire(case)
        for split in range(len(data)+1):
            reconstructed, = list(parse((data[:split],data[split:])))
            assert cuts(reconstructed) == paths(reconstructed) == result
        evidence.append(dict(result=result,splits=len(data)+1))
    print(json.dumps(evidence))


def bench(method):
    times = list(range(9,2410,20))
    durations = [b-a for a,b in zip([0,*times],[*times,2420])]
    gaps = [(max(1,g-3),g+3) for g in durations]
    case = (32,0,2420,32,[x%32 for x in times],gaps,[2-i%5 for i in range(len(times))])
    stream = wire(case)
    t = time.perf_counter()
    parsed, = parse(stream[p:p+4096] for p in range(0,len(stream),4096))
    result = method(parsed)
    print(json.dumps(dict(route=method.__name__,bytes=len(stream),events=len(times),
                          seconds=time.perf_counter()-t,
                          rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,result=result)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("method",choices=["probe","paths","cuts"])
    args = parser.parse_args()
    if args.method == "probe":
        probe()
    else:
        bench({"paths":paths,"cuts":cuts}[args.method])
