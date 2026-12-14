import unittest
import numpy as np
from pt import Sampler, Model, Proposal
from pt.exact import joint, kernel, audit, diagnose
from tools.reference_diagnostic import scalar_kernel, scalar_audit

class DiagnosticTests(unittest.TestCase):
    def test_complete_reference(self):
        cases = [(Model(), (1,.25)), (Model(), (1,.5,0)),
                 (Model((0,1,2),(2,0,1)), (1,.5,0))]
        for model, betas in cases:
            mix = (.25,)*len(betas)
            for phases in [(0,), (1,), (0,1), (1,0)]:
                with self.subTest(betas=betas, phases=phases, prior=model.prior):
                    states,p,k = kernel(model, betas, Proposal(clockwise=.8), mix, phases)
                    ss,pp,kk = scalar_kernel(model, betas, Proposal(clockwise=.8), mix, phases)
                    self.assertEqual(states,ss)
                    self.assertLess(np.max(np.abs(np.asarray(p)-pp)),1e-12)
                    self.assertLess(np.max(np.abs(k-kk)),1e-12)
                    result = audit(p,k);ref=scalar_audit(pp,kk)
                    self.assertTrue(result["passed"])
                    self.assertLess(np.max(np.abs(np.asarray(result["stationarity_residuals"])-ref["stationarity_residuals"])),1e-12)
                    self.assertLess(abs(result["stationarity_error"]-ref["stationarity_error"]),1e-12)
    def test_nonreversibility_and_perturbation(self):
        states,p,k = joint(Model(), (1,.25), Proposal(), (.25,.25))
        result = audit(p,k)
        self.assertTrue(result["passed"])
        self.assertGreater(result["balance_error"],1e-6)
        corrupt = k.copy();i,j=np.unravel_index(np.argmax(corrupt),corrupt.shape)
        delta=corrupt[i,j]/3;corrupt[i,j]-=delta;corrupt[i,(j+1)%len(p)]+=delta
        result=audit(p,corrupt)
        self.assertFalse(result["passed"])
        self.assertLess(result["row_error"],1e-12)
        self.assertGreater(abs(result["stationarity_witness"]["residual"]),1e-6)
    def test_bad_numeric_and_row(self):
        p=(.5,.5)
        for value in [float("nan"),float("inf"),-.1,1.1]:
            result=audit(p,[[value,0],[0,1]])
            self.assertFalse(result["passed"]);self.assertIsNotNone(result["invalid_transition"])
        result=audit(p,[[.2,.3],[0,1]])
        self.assertFalse(result["passed"]);self.assertEqual(result["row_witness"]["origin"],0)
        for p in [(float("nan"),1),(-.5,1.5),(.2,.2)]:
            self.assertFalse(audit(p,[[1,0],[0,1]])["passed"])
    def test_scope_samples_and_warmup(self):
        s=Sampler(warmup=3)
        self.assertEqual(diagnose(s)["status"],"pending")
        s.run(20);before=tuple(s.collector.samples);step=s.step
        for phases in [(0,), (1,), (0,1), (1,0)]:
            r=diagnose(s,phases);self.assertTrue(r["passed"])
            self.assertEqual(r["scope"]["phases"],phases)
            self.assertEqual(r["scope"]["model_id"],s.model.identity)
            self.assertEqual(r["scope"]["mixtures"],s.warmup.frozen.mixtures)
        self.assertEqual(diagnose(s)["scope"]["phases"],(step%2,))
        self.assertEqual(tuple(s.collector.samples),before);self.assertEqual(s.step,step)
    def test_plan_events(self):
        for betas in [(1,.25),(1,.5,0)]:
            s=Sampler(betas=betas,warmup=0)
            for _ in range(4):
                expected=diagnose(s)["scope"]["exchange_pairs"][0]
                event=s.advance()
                self.assertEqual(expected,tuple((e[0],e[1]) for e in event["swaps"]))
    def test_input_validation(self):
        for betas,mix,phases in [((1,.5),(.25,),(0,)),((1,.5),(.25,.25),()),((1,.5),(.25,.25),(2,))]:
            with self.assertRaises(ValueError):kernel(Model(),betas,Proposal(),mix,phases)
        with self.assertRaises(ValueError):kernel(Model(),(1,.8,.4,0),Proposal(),(.25,)*4)
