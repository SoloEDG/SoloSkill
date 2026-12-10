import json
import math
import random
import os
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal, localcontext
from dataclasses import replace
from survival.observations import Cohort, Observation
from survival.stream import RecordStream
from survival.timeline import Grid
from survival.objective import evaluate, likelihood, event_posterior
from survival.training import State, train_step
from survival.diagnostics import exposure_report


def quadrature(grid, o, logs):
    """Independent 50-digit composite Simpson with Richardson extrapolation.

    Evaluate first-event density directly at each quadrature node. No production
    exposure compiler, analytic interval integral, or likelihood code is used.
    """
    with localcontext() as ctx:
        ctx.prec = 50
        D = lambda x: Decimal.from_float(float(x))
        ends = [Decimal(0)] + list(map(D, grid.ends))
        rates = [[D(x).exp() for x in row] for row in logs]
        totals = [sum(row) for row in rates]
        probability = Decimal(0)
        for b in range(len(logs)):
            lo, hi = max(D(o.last_clear), ends[b]), min(D(o.exit), ends[b+1])
            if lo >= hi:
                continue
            prefix = sum(totals[a] * max(Decimal(0), min(lo, ends[a+1]) - max(D(o.entry), ends[a]))
                         for a in range(len(logs)))
            rate = rates[b][o.cause-1] if o.cause else totals[b]
            def simpson(n):
                step = (hi-lo) / n
                value = Decimal(0)
                for i in range(n+1):
                    density = rate * (-prefix-totals[b]*step*i).exp()
                    value += density * (1 if i in (0,n) else (4 if i % 2 else 2))
                return value * step / 3
            coarse, fine = simpson(64), simpson(128)
            probability += (16*fine-coarse)/15
        return float(-probability.ln())


class Interval(unittest.TestCase):
    def setUp(self):
        self.g = Grid((1., 2., 4.))
        self.logs = tuple(tuple(math.log(x) for x in row) for row in
                          ((.07,.19,.11),(.31,.05,.13),(.17,.23,.03)))
        self.state = State(self.logs, ((0.,0.,0.),)*3)

    def test_quadrature_and_independent_perturbation(self):
        max_loss_error = max_gradient_error = 0.0
        for cause in (0, 2):
            o = Observation('x', .25, 3.7, cause, last_clear=.6)
            compiled = self.g.compile((o,))
            r = evaluate(compiled, self.logs)
            self.assertEqual(likelihood(compiled,self.logs), r.loss)
            max_loss_error = max(max_loss_error, abs(r.loss-quadrature(self.g,o,self.logs)))
            for b in range(3):
                for c in range(3):
                    h = 1e-5
                    plus, minus = [list(row) for row in self.logs], [list(row) for row in self.logs]
                    plus[b][c] += h
                    minus[b][c] -= h
                    derivative = (quadrature(self.g,o,plus)-quadrature(self.g,o,minus))/(2*h)
                    max_gradient_error = max(max_gradient_error, abs(derivative-r.gradient[b][c]))
        print('interval oracle errors:', dict(loss=max_loss_error, gradient=max_gradient_error))
        self.assertLessEqual(max_loss_error, 1e-10)
        self.assertLessEqual(max_gradient_error, 1e-6)

    def test_tiny_intervals_and_probabilities(self):
        for lo, hi, logs in ((1.-5e-9,1.+5e-9,self.logs), (2.,2.+1e-8,self.logs),
                              (.5,3.,((-700.,-701.,-702.),)*3),
                              (.5,.5+1e-8,((-740.,-740.,-740.),)*3)):
            for cause in (0, 1):
                o = Observation('x', .1, hi, cause, last_clear=lo)
                compiled = self.g.compile((o,))
                r = evaluate(compiled, logs)
                self.assertLessEqual(abs(r.loss-quadrature(self.g,o,logs)),1e-10)
                joint = event_posterior(compiled[0],logs)
                self.assertAlmostEqual(math.fsum(v for row in joint for v in row),1.,places=14)
                for b in range(3):
                    for c in range(3):
                        plus, minus = [list(row) for row in logs], [list(row) for row in logs]
                        plus[b][c] += 1e-4; minus[b][c] -= 1e-4
                        # Subnormal exp rounding is not differentiable; use the independent oracle.
                        d = (quadrature(self.g,o,plus)-quadrature(self.g,o,minus))/2e-4
                        self.assertLessEqual(abs(d-r.gradient[b][c]),1e-6)

    def test_posterior_partition_and_entry(self):
        for cause in (0,1,3):
            o = Observation('x',.25,3.8,cause,last_clear=.6)
            compiled = self.g.compile((o,))
            joint = event_posterior(compiled[0],self.logs)
            self.assertAlmostEqual(math.fsum(v for row in joint for v in row),1.,places=14)
            if cause:
                self.assertTrue(all(v==0 for row in joint for c,v in enumerate(row) if c!=cause-1))
            cuts = (.6,1.,1.7,2.,3.8)
            parts = [replace(o,last_clear=lo,exit=hi) for lo,hi in zip(cuts,cuts[1:])]
            mass = sum(math.exp(-likelihood(self.g.compile((p,)),self.logs)) for p in parts)
            self.assertAlmostEqual(mass,math.exp(-likelihood(compiled,self.logs)),places=14)
            at_zero = replace(o,entry=0.)
            self.assertAlmostEqual(likelihood(self.g.compile((at_zero,)),self.logs)-likelihood(compiled,self.logs),
                                   .25*sum(math.exp(x) for x in self.logs[0]),places=14)

    def test_atomic_validation_and_no_step(self):
        cohort = Cohort(3)
        row = dict(id='x',entry=.5,last_clear=1.,exit=2.,cause=0)
        cohort.publish([row]); snapshot = cohort.snapshot()
        for change in (dict(last_clear=.4),dict(last_clear=2.),dict(last_clear=3.),
                       dict(last_clear=None),dict(last_clear=float('nan')),dict(cause=4)):
            stream = RecordStream(cohort)
            with self.assertRaises(ValueError):
                stream.feed((json.dumps(dict(row,revision=1,**change))+'\n').encode())
            self.assertEqual(cohort.snapshot(),snapshot)
        original = self.state.fingerprint
        for bad in (replace(snapshot[0],last_clear=.4),replace(snapshot[0],exit=5.),replace(snapshot[0],cause=4)):
            with self.assertRaises(ValueError):
                train_step(self.state,self.g,(bad,))
            self.assertEqual(self.state.fingerprint,original)
            self.assertEqual(self.state.step,0)
        with self.assertRaises(ValueError):
            train_step(State(((-1000.,)*3,)*3,((0.,)*3,)*3),self.g,snapshot)
        self.assertEqual(exposure_report(self.g,iter(snapshot),3)['censored'],0)

    def test_cli_interval_update_and_checkpoint(self):
        with tempfile.TemporaryDirectory(dir=os.getcwd()) as folder:
            input_path = os.path.join(folder, 'rows.jsonl')
            checkpoint = os.path.join(folder, 'checkpoint.json')
            rows = [dict(id='known',entry=.25,last_clear=.6,exit=3.7,cause=2),
                    dict(id='unknown',entry=.25,last_clear=1.,exit=3.7,cause=0)]
            with open(input_path,'w') as f:
                for row in rows:
                    f.write(json.dumps(row)+'\n')
            output = subprocess.check_output([sys.executable,'-m','survival',input_path,
                       '--ends','1,2,4','--causes','3','--steps','1','--workers','2',
                       '--checkpoint',checkpoint],text=True)
            report = json.loads(output)
            self.assertEqual(report['step'],1)
            self.assertEqual(len(report['observations']),2)
            for observation in report['observations']:
                self.assertTrue(math.isfinite(observation['loss']))
                self.assertEqual(len(observation['gradient']),3)
                self.assertAlmostEqual(sum(observation['segments']),1.)
                self.assertAlmostEqual(sum(observation['causes']),1.)
            self.assertEqual(report['diagnostics']['censored'],0)
            with open(checkpoint) as f:
                self.assertEqual(json.load(f)['payload']['step'],1)

    def test_training_order_and_processes(self):
        grid = Grid(tuple(range(1,33)))
        rows = tuple(Observation(str(i),.25+(i%3)*.1,15+i%13,i%4,
                                 weight=.5+(i%7)/3,last_clear=3+i%9) for i in range(2000))
        state = State(((math.log(.05),math.log(.1),math.log(.15)),)*32,((.01,-.02,.03),)*32)
        result = evaluate(grid.compile(rows),state.log_rates)
        a, report = train_step(state,grid,rows)
        self.assertEqual(a.step,1)
        for b in range(32):
            for c in range(3):
                v = .8*state.velocity[b][c]+result.gradient[b][c]/result.mass
                self.assertEqual(a.velocity[b][c],v)
                self.assertEqual(a.log_rates[b][c],state.log_rates[b][c]-.01*v)
        shuffled = list(rows); random.Random(37).shuffle(shuffled)
        worst = 0.
        for ordered, workers in ((tuple(reversed(rows)),1),(shuffled,3),(rows,4)):
            other, r = train_step(state,grid,ordered,workers)
            for ar,br in zip(a.log_rates+a.velocity,other.log_rates+other.velocity):
                worst = max(worst,max(abs(x-y) for x,y in zip(ar,br)))
            self.assertLessEqual(abs(report['loss']-r['loss']),1e-12)
        print('interval multiprocess/order max update error:',worst)
        self.assertLessEqual(worst,1e-12)
