import json,unittest
from gaussian import posterior,fit,predict,Reader
class Core(unittest.TestCase):
 def test_analytic(self):
  p=fit([dict(id='a',x=[1.],y=2.,precision=3.)])
  self.assertAlmostEqual(p['mean'][0],1.5)
  self.assertAlmostEqual(p['covariance'][0][0],.25)
  self.assertAlmostEqual(predict(p,[2.])['observation_variance'],2.)
 def test_resumed(self):
  a=dict(id='a',x=[1.,2.],y=3.,precision=2.)
  b=dict(id='b',x=[2.,1.],y=-1.,precision=4.)
  x=fit([a,b]);y=fit([b],fit([a]))
  for key in ('mean','natural'):
   for u,v in zip(x[key],y[key]):self.assertAlmostEqual(u,v)
 def test_invalid(self):
  for a in ([[0.]],[[float('nan')]],[[1.,2.],[0.,1.]]):
   with self.assertRaises(ValueError):posterior(a,[0.]*len(a))
 def test_cuts(self):
  row=dict(id='a',x=[1.,2.],y=3.,precision=2.)
  raw=(json.dumps(row)+chr(10)).encode()
  for i in range(len(raw)+1):
   p=Reader();self.assertEqual(p.feed(raw[:i])+p.feed(raw[i:],True),[row])
  with self.assertRaises(ValueError):Reader().feed(raw[:-1],True)
if __name__=='__main__':unittest.main()
