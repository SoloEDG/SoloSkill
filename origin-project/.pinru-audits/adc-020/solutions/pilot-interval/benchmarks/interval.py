"""Five preloaded, likelihood-only rounds for the task's fixed workload."""
import sys, os, math, time, statistics, json, platform
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from survival.observations import Observation
from survival.timeline import Grid
from survival.objective import likelihood

def main():
    grid = Grid(tuple(range(1, 33)))
    rows = tuple(Observation(str(i), .25 + (i % 3) * .1, 15 + i % 13,
                             i % 4, last_clear=3 + i % 9) for i in range(2000))
    compiled = grid.compile(rows)
    rates = ((math.log(.05), math.log(.1), math.log(.15)),) * 32
    times = []
    for _ in range(5):
        start = time.perf_counter()
        loss = likelihood(compiled, rates)
        times.append((time.perf_counter() - start) * 1000)
    median = statistics.median(times)
    print(json.dumps(dict(python=sys.version, platform=platform.platform(),
                         milliseconds=times, median_ms=median, loss=loss,
                         limit_ms=80, passed=median <= 80)))
    if median > 80:
        raise SystemExit('interval likelihood exceeded 80 ms')

if __name__ == '__main__':
    main()
