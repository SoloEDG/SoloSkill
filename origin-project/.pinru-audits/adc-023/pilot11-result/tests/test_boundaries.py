"""Boundary contracts checked independently of collector implementation."""
import dataclasses
import random
import unittest
from arl.environment import Process
from arl.fragments import Fragment, Transition, replay
from arl.handoff import Samplers
from arl.learner import evaluate
from arl.model import Policy
from arl.sampling import Actor


class ScriptedProcess:
    """Every episode has two steps and distinct final/reset observations."""
    def __init__(self, terminated=False, reset_observation=-1):
        self.clock = 0
        self.terminated = terminated
        self.reset_observation = reset_observation

    def step(self, action):
        self.clock += 1
        end = self.clock == 2
        return (7 if end else 1), 1.0, end and self.terminated, end and not self.terminated

    def reset(self):
        self.clock = 0
        return self.reset_observation


def scripted(terminated=False, reset_observation=-1):
    a = Actor(0)
    a.env = ScriptedProcess(terminated, reset_observation)
    a.observation = 1
    return a


class Boundaries(unittest.TestCase):
    def test_real_successors_and_rng_oracle(self):
        p = Policy()
        for i in range(32):
            a = Actor(i)
            env = Process(23 + i)
            rng = random.Random(1023 + i)
            observation, hidden, episode, position = env.reset(), 0.0, 0, 0
            for _ in range(16):
                f = a.sample(p, 8)
                self.assertEqual(f.identity, (i, episode, position))
                self.assertEqual(f.hidden, hidden)
                for row in f.rows:
                    self.assertEqual(row.observation, observation)
                    h, probability, _ = p.forward(observation, hidden)
                    action = int(rng.random() < probability)
                    self.assertEqual(row.action, action)
                    nxt, reward, term, trunc = env.step(action)
                    self.assertEqual((row.next_observation, row.reward, row.terminated, row.truncated),
                                     (nxt, reward, term, trunc))
                    observation, hidden = nxt, h
                    position += 1
                    if term or trunc:
                        observation, hidden = env.reset(), 0.0
                        position, episode = 0, episode + 1
                self.assertEqual(a.rng.getstate(), rng.getstate())
                self.assertEqual(a.env.rng.getstate(), env.rng.getstate())

    def test_truncation_bootstrap_and_exact_cut_reset(self):
        p = Policy()
        for lengths in ((2,), (1, 1)):
            a = scripted()
            for length in lengths:
                last = a.sample(p, length)
            self.assertTrue(last.rows[-1].truncated)
            h = replay(p, last)[0][-1]
            expected = 1.0 + .97 * p.forward(7, h)[2]
            self.assertAlmostEqual(evaluate(p, last).targets[-1], expected, delta=1e-12)
            self.assertEqual((a.episode, a.position, a.hidden, a.observation), (1, 0, 0.0, -1))
            following = a.sample(p, 1)
            self.assertEqual(following.identity, (0, 1, 0))
            self.assertEqual(following.hidden, 0.0)
            self.assertEqual(following.rows[0].observation, -1)

    def test_terminal_successor_independent(self):
        p = Policy()
        f = scripted(True).sample(p, 2)
        for obs in (-1e200, -7, 0, 7, 1e200):
            row = dataclasses.replace(f.rows[-1], next_observation=obs)
            changed = dataclasses.replace(f, rows=f.rows[:-1] + (row,))
            self.assertEqual(evaluate(p, changed).targets[-1], 1.0)
            self.assertEqual(evaluate(p, changed).advantages[-1], evaluate(p, f).advantages[-1])

    def test_reset_observation_does_not_change_previous_target(self):
        p = Policy()
        results = [evaluate(p, scripted(False, obs).sample(p, 2)).targets[-1] for obs in (-9, 0, 9)]
        self.assertEqual(results, [results[0]] * 3)

    def test_every_legal_cut_last_target(self):
        p = Policy()
        seen = set()
        # Seed 23 actors supply natural terminal and horizon boundaries.
        for actor_id in range(8):
            a = Actor(actor_id)
            full = a.sample(p, 100)
            seen.add((full.rows[-1].terminated, full.rows[-1].truncated))
            expected = evaluate(p, full).targets[-1]
            n = len(full.rows)
            action_state, env_state = a.rng.getstate(), a.env.rng.getstate()
            following = a.sample(p, 8)
            for mask in range(1 << (n - 1)):
                b = Actor(actor_id)
                ends = [k for k in range(1, n) if mask & (1 << (k - 1))] + [n]
                rows, start = [], 0
                for end in ends:
                    piece = b.sample(p, end - start)
                    rows.extend(piece.rows)
                    start = end
                self.assertEqual(tuple(rows), full.rows)
                self.assertLessEqual(abs(evaluate(p, piece).targets[-1] - expected), 1e-12)
                self.assertEqual(action_state, b.rng.getstate())
                self.assertEqual(env_state, b.env.rng.getstate())
                self.assertEqual(following, b.sample(p, 8))
            if len(seen) == 2:
                break
        self.assertEqual(seen, {(True, False), (False, True)})

    def test_previous_target_change_leaves_next_episode_unchanged(self):
        p = Policy()
        a, b = scripted(), scripted()
        f, original = a.sample(p, 2), b.sample(p, 2)
        changed_row = dataclasses.replace(f.rows[-1], next_observation=-7)
        changed = dataclasses.replace(f, rows=f.rows[:-1] + (changed_row,))
        self.assertNotEqual(evaluate(p, changed).targets[-1], evaluate(p, original).targets[-1])
        self.assertEqual(a.rng.getstate(), b.rng.getstate())
        # Two subsequent episodes preserve identities, reset hidden state and actions.
        for episode in (1, 2):
            x, y = a.sample(p, 2), b.sample(p, 2)
            self.assertEqual(x, y)
            self.assertEqual(x.identity, (0, episode, 0))
            self.assertEqual(x.hidden, 0.0)
        self.assertEqual(f, original)  # immutable retained handoff

    def test_spawn_transport_preserves_boundaries(self):
        p = Policy()
        local = [Actor(i) for i in range(2)]
        boundaries = set()
        with Samplers(actors=2, rounds=16, length=8) as workers:
            for _ in range(16):
                workers.dispatch(p)
                batch = sorted((workers.receive(), workers.receive()), key=lambda f: f.actor)
                for f in batch:
                    self.assertEqual(f, local[f.actor].sample(p, 8))
                    self.assertEqual(evaluate(p, f), evaluate(p, local_fragment(f)))
                    boundaries.add((f.rows[-1].terminated, f.rows[-1].truncated))
            self.assertEqual(len(workers.pids), 2)
        self.assertIn((True, False), boundaries)
        self.assertIn((False, True), boundaries)


def local_fragment(f):
    return Fragment(f.actor, f.episode, f.start, f.version, f.hidden, tuple(f.rows))


if __name__ == "__main__":
    unittest.main()
