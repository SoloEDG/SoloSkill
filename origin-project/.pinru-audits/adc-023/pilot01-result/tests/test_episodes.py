import dataclasses as dc
import math
import random
import unittest
from arl.episodes import EpisodeLearner
from arl.fragments import Fragment, Transition
from arl.learner import TrainState, evaluate, frozen_loss, update
from arl.model import Policy
from arl.handoff import Samplers
from arl.sampling import Actor


def initial():
    return TrainState(Policy(4, (0.6, 0.3, 0.2, -0.4, 0.2, 0.8, -0.1)),
                      (0.2, -0.3, 0.4, 0.1, 0.5, -0.2, 0.1), 7)


def workload():
    result = []
    for actor in range(32):
        a = Actor(actor, seed=23)
        for i in range(16):
            # Real behavior lag and changing behavior within episodes.
            p = Policy(i % 3, tuple(w + (i % 3)*0.03 for w in Policy().theta))
            result.append(a.sample(p, 8))
    return tuple(result)


def reference_fragments(fs):
    groups = {}
    for f in fs:
        groups.setdefault((f.actor, f.episode), []).append(f)
    result = []
    for key, group in sorted(groups.items()):
        group.sort(key=lambda f: f.start)
        rows = tuple(row for f in group for row in f.rows)
        if group[0].start == 0 and (rows[-1].terminated or rows[-1].truncated):
            result.append(Fragment(*key, 0, max(f.version for f in group), 0.0, rows))
    return result


class Episodes(unittest.TestCase):
    def assert_numeric(self, a, b):
        self.assertEqual(a[0].step, b[0].step)
        self.assertEqual(a[0].policy.version, b[0].policy.version)
        aa = (*a[0].policy.theta, *a[0].momentum)
        bb = (*b[0].policy.theta, *b[0].momentum)
        for x, y in zip(aa, bb):
            self.assertLessEqual(abs(x-y), 1e-10)
        self.assertEqual(len(a[1]), len(b[1]))
        for x, y in zip(a[1], b[1]):
            self.assertEqual(x.count, y.count)
            for u, v in zip((x.loss, *x.gradient, *x.targets, *x.advantages),
                            (y.loss, *y.gradient, *y.targets, *y.advantages)):
                self.assertLessEqual(abs(u-v), 1e-10)

    def test_workload_orders_and_cuts(self):
        fs = workload()
        reference = update(initial(), reference_fragments(fs))
        for seed in range(5):
            # Repartition every input fragment into independently delivered rows.
            pieces = [Fragment(f.actor, f.episode, f.start+i, f.version,
                               f.hidden + .31*i, (r,))
                      for f in fs for i, r in enumerate(f.rows)] if seed % 2 else list(fs)
            random.Random(seed).shuffle(pieces)
            engine = EpisodeLearner(initial())
            for f in pieces:
                before = engine.state
                engine.receive(f)
                peak = engine.peak_retained_rows
                self.assertFalse(engine.receive(f))
                self.assertEqual(engine.peak_retained_rows, peak)
                self.assertIs(engine.state, before)
            self.assertEqual(engine.retained_rows, sum(len(f.rows) for f in fs))
            # All stored rows are the original immutable input objects.
            inputs = {id(r) for f in fs for r in f.rows}
            retained = {id(r) for p in engine._episodes.values()
                        for f in p.fragments.values() for r in f.rows}
            self.assertEqual(inputs, retained)
            self.assert_numeric(engine.commit(), reference)
            state = engine.state
            for f in pieces:
                self.assertFalse(engine.receive(f))
            self.assertEqual(engine.commit(), (state, ()))
            self.assertEqual(engine.state.step, initial().step+1)

    def test_validation_recovery_and_pending(self):
        row = Transition(1, 1, .5, -1, False, False, -.6)
        end = Transition(-1, 0, 1, 1, False, True, -.4)
        first = Fragment(0, 0, 0, 0, .9, (row,))
        last = Fragment(0, 0, 1, 1, -.8, (end,))
        engine = EpisodeLearner(initial())
        engine.receive(first)
        self.assertEqual(engine.commit(), (initial(), ()))
        wrong = [dc.replace(first, hidden=.8),
                 dc.replace(last, version=99),
                 dc.replace(last, rows=(dc.replace(end, observation=1),)),
                 Fragment(0, 0, 0, 0, 0, (row, end)),
                 dc.replace(last, start=.5)]
        for bad in wrong:
            before = (engine.state, engine.retained_rows, engine.peak_retained_rows)
            with self.assertRaises(ValueError):
                engine.receive(bad)
            self.assertEqual(before, (engine.state, engine.retained_rows, engine.peak_retained_rows))
        engine.receive(last)
        self.assert_numeric(engine.commit(), update(initial(), [Fragment(0, 0, 0, 1, 0, (row, end))]))
        with self.assertRaises(ValueError):
            engine.receive(dc.replace(last, hidden=0))
        self.assertFalse(engine.receive(last))

    def test_terminal_holes_and_atomic_commit(self):
        rows = (Transition(1, 0, 0, 1, False, False, -.5),
                Transition(1, 1, 1, -1, True, False, -.5))
        e = EpisodeLearner(initial())
        tail = Fragment(0, 0, 1, 1, 0, rows[1:])
        e.receive(tail)
        self.assertEqual(e.commit(), (initial(), ()))
        with self.assertRaises(ValueError):
            e.receive(Fragment(0, 0, 2, 0, 0, rows[:1]))
        e.receive(Fragment(0, 0, 0, 0, 0, rows[:1]))
        with self.assertRaises(ValueError):
            e.commit(lr=-1)
        self.assertEqual(e.state, initial())
        self.assertEqual(e.commit()[0].step, initial().step+1)
        # A boundary arriving before later data also rejects transactionally.
        e = EpisodeLearner(initial())
        e.receive(Fragment(0, 1, 2, 0, 0, rows[:1]))
        with self.assertRaises(ValueError):
            e.receive(Fragment(0, 1, 1, 0, 0, rows[1:]))
        self.assertEqual(e.retained_rows, 1)

    def test_full_episode_fixed_target_gradient(self):
        f = reference_fragments(workload())[1]
        p = initial().policy
        result = evaluate(p, f)
        for j, g in enumerate(result.gradient):
            a, b = list(p.theta), list(p.theta)
            a[j] += 1e-6
            b[j] -= 1e-6
            numeric = (frozen_loss(Policy(4, a), f, result.targets, result.advantages)-
                       frozen_loss(Policy(4, b), f, result.targets, result.advantages))/2e-6
            self.assertLess(abs(g-numeric), 1e-8)

    def test_spawn_complete_episode_pipeline(self):
        engine = EpisodeLearner(initial())
        fragments = []
        with Samplers(actors=2, rounds=16, length=8) as samplers:
            for _ in range(16):
                samplers.dispatch(Policy())
                batch = [samplers.receive() for _ in range(2)]
                fragments.extend(batch)
                for f in reversed(batch):
                    engine.receive(f)
                self.assertEqual(engine.state, initial())
            self.assertEqual(len(samplers.pids), 2)
        self.assert_numeric(engine.commit(), update(initial(), reference_fragments(fragments)))

    def test_sampler_final_observation(self):
        # Deterministic horizon; reset observation differs from final observation.
        a = Actor(0)
        a.env.step = lambda action: (-7, 1., False, True)
        a.env.reset = lambda: 9
        f = a.sample(Policy(), 8)
        self.assertEqual(f.rows[-1].next_observation, -7)
        self.assertEqual(a.observation, 9)
        self.assertEqual(a.hidden, 0)


if __name__ == "__main__":
    unittest.main()
