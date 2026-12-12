import unittest
import numpy as np
from particle import Engine,Gaussian,Finite,Nonlinear
from particle.randomness import Randomness
from benchmarks.oracles import finite_paths,kalman

class Core(unittest.TestCase):
    def test_repeatability(self):
        a,b=[Engine(Nonlinear(),n=300,lag=3,seed=29) for _ in range(2)]
        for t in range(20):
            self.assertEqual(a.step(t,t/10),b.step(t,t/10))
            np.testing.assert_array_equal(a.states,b.states)
    def test_weights(self):
        e=Engine(Gaussian(),n=1000)
        for t in range(30):
            r=e.step(t,np.sin(t));self.assertAlmostEqual(e.weights.probabilities.sum(),1,places=12)
            self.assertGreaterEqual(r['ess'],1-1e-8);self.assertLessEqual(r['ess'],1000+1e-8)
    def test_history_bounds(self):
        e=Engine(Gaussian(),n=100,lag=4)
        for t in range(100):e.step(t,.1)
        self.assertEqual(len(e.history.frames),5)
        self.assertEqual(e.history.bytes,5*100*24)
        for f in e.history.frames:self.assertTrue(np.all((f.parents>=0)&(f.parents<100)))
    def test_neutral_finite(self):
        e=Engine(Finite([.5,.5],[[1,0],[0,1]],[[.5,.5],[.5,.5]]),n=1000)
        for t in range(10):r=e.step(t,t%2)
        self.assertAlmostEqual(r['log_evidence'],10*np.log(.5),places=12)
        self.assertEqual(e.smoother.summary(0)['mean'],r['mean'])
    def test_resampling(self):
        r=Randomness(29);p=np.array([0.,1.,0.]);self.assertTrue(np.all(r.resample(p)==1))
    def test_oracle(self):
        ref=finite_paths([.5,.5],[[1,0],[0,1]],[[.8,.2],[.2,.8]],[0,1]);self.assertAlmostEqual(ref['evidence'],.16)
        self.assertAlmostEqual(ref['means'][0],.5)
        k=kalman([None,None],a=1,q=1,variance=0);np.testing.assert_array_equal(k[:,1],[0,1])
    def test_admission_order(self):
        e=Engine(Gaussian(),n=10);e.step(0,0)
        with self.assertRaises(ValueError):e.step(0,0)
        with self.assertRaises(ValueError):e.step(-1,0)
        self.assertEqual(e.clock.last,0)
if __name__=='__main__':unittest.main()
