import unittest
import numpy as np
from pt import Sampler,Proposal,Model
from pt.frequency import cycle_kernel,moments,cycle_frequency
from pt.exact import joint,audit
from tools.frequency_check import independent_cycle,direct_moments

class FrequencyTests(unittest.TestCase):
    def test_independent_finite_length(self):
        args=(Model(),(1,.25),Proposal(hold=.9),(.25,.25))
        states,pi,k=cycle_kernel(*args);ss,pp,kk=independent_cycle(*args)
        self.assertEqual(states,ss)
        np.testing.assert_allclose(k,kk,atol=1e-14,rtol=0)
        g=np.asarray([float(s[0]==0) for s in states])
        for n in (1,2,11,512):
            a,v=moments(pi,k,g,n);b,w,_=direct_moments(pp,kk,g,n)
            self.assertLess(abs(v-w),1e-12);self.assertAlmostEqual(a,b,places=14)
        self.assertGreater(moments(pi,k,g,512)[1],float(pi@g)*(1-float(pi@g))/512)

    def test_timing(self):
        s=Sampler(warmup=0,proposal=Proposal(hold=.9))
        self.assertFalse(s.cycle_frequency()["available"])
        s.run(1);self.assertFalse(s.cycle_frequency()["available"])
        s.run(1);a=s.cycle_frequency()
        self.assertEqual(a["count"],1);self.assertEqual(a["endpoint_steps"],(1,))
        self.assertEqual(a["frequency"],float(s.collector.samples[1].state==0))
        s.run(1);self.assertEqual(a,s.cycle_frequency())
        s.run(1);self.assertEqual(s.cycle_frequency()["endpoint_steps"],(1,3))
        self.assertIsNone(s.collector.summary(8)["stderr"])
        with self.assertRaises(ValueError):cycle_frequency(s.collector.samples[::2],s.model,s.betas,s.proposal,s.warmup.current())

    def test_path(self):
        a=Sampler(warmup=0,proposal=Proposal(hold=.9));b=Sampler(warmup=0,proposal=Proposal(hold=.9))
        frozen=a.warmup.frozen
        for i in range(30):
            self.assertEqual(a.advance(),b.advance())
            if i%5==0:a.cycle_frequency()
        self.assertEqual(a.collector.samples,b.collector.samples)
        self.assertIs(a.warmup.frozen,frozen)
        self.assertEqual(len(a.collector.samples),30)

    def test_preconditions(self):
        for s in (Sampler(warmup=2),Sampler(warmup=0,initial=(0,0))):
            s.run(10)
            with self.assertRaises(ValueError):s.cycle_frequency()
        s=Sampler(warmup=0);s.run(2);old=s.proposal
        s.proposal=Proposal(hold=.8);s.advance();s.proposal=old
        with self.assertRaises(ValueError):s.cycle_frequency()

    def test_audit(self):
        _,pi,k=joint(Model(),(1,.25),Proposal(hold=.9),(.25,.25))
        result=audit(pi,k)
        self.assertTrue(result["passed"])
        self.assertGreater(result["balance_error"],1e-6)
        self.assertLess(result["stationarity_error"],1e-12)

    def test_three_slot_asymmetric(self):
        args=(Model((1,2,1),(3,1,2)),(1,.3,0),Proposal(clockwise=.8,hold=.4),(.2,.4,.6))
        states,pi,k=cycle_kernel(*args);_,pp,kk=independent_cycle(*args)
        np.testing.assert_allclose(k,kk,atol=1e-14,rtol=0)
        g=np.asarray([float(s[0]==1) for s in states])
        self.assertLess(abs(moments(pi,k,g,20)[1]-direct_moments(pp,kk,g,20)[1]),1e-12)
