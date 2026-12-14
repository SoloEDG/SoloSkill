import unittest,math
from pt import Sampler,Model,Proposal
from pt.exact import joint,local_matrix,audit
class Tests(unittest.TestCase):
    def test_repeat(self):
        a=Sampler();b=Sampler()
        self.assertEqual([a.advance() for _ in range(300)],[b.advance() for _ in range(300)])
    def test_freeze_samples(self):
        s=Sampler(warmup=7);s.run(17);self.assertEqual(len(s.collector.samples),10);self.assertEqual(s.collector.samples[0].step,7)
        frozen=s.warmup.frozen;s.run(30);self.assertEqual(frozen,s.warmup.frozen)
        for x in s.collector.samples:self.assertEqual(x.beta,1);self.assertEqual(x.slot,0)
    def test_local_balance(self):
        m=Model()
        for beta in [0,.25,.5,1]:
            p=m.weights(beta);k=local_matrix(m,beta,Proposal(clockwise=.8),.25)
            self.assertLess(max(abs(p[i]*k[i][j]-p[j]*k[j][i]) for i in range(8) for j in range(8)),1e-14)
    def test_joint_stationarity(self):
        m=Model();states,p,k=joint(m,(1,.25),Proposal(),(.25,.25))
        self.assertLess(max(abs(math.fsum(p[i]*k[i][j] for i in range(64))-p[j]) for j in range(64)),1e-14)
        self.assertLess(max(abs(sum(r)-1) for r in k),1e-14)
    def test_zero_likelihood_beta0(self):
        m=Model((1,2,3),(2,0,1));self.assertAlmostEqual(m.weights(0)[1],1/3)
        s=Sampler(m,(1,0),initial=(0,1));s.run(100)
        for r,b in zip(s.replicas,s.betas):self.assertTrue(math.isfinite(r.energy.mass(b)))
    def test_cache_identity(self):
        s=Sampler();s.run(100)
        for r in s.replicas:self.assertEqual(r.energy.model_id,s.model.identity);self.assertEqual(r.energy,s.model.energy(r.energy.state))
    def test_slots_replicas(self):
        s=Sampler(warmup=0);ids=set();swaps=0
        for _ in range(200):
            e=s.advance();self.assertEqual(sorted(r.identity for r in s.replicas),[0,1]);swaps+=sum(x[3] for x in e['swaps']);ids.add(s.collector.samples[-1].replica)
        self.assertGreater(swaps,0);self.assertEqual(ids,{0,1})
    def test_invalid(self):
        with self.assertRaises(ValueError):Sampler(betas=(.5,1))
        with self.assertRaises(ValueError):Model((0,0),(1,1))
if __name__=='__main__':unittest.main()
