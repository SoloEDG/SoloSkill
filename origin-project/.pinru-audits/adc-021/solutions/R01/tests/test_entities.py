import os
import unittest
from dataclasses import replace
from unittest.mock import patch
import numpy as np
from contrastive.entities import EntityTrainer, entity_reference, graph, entity_loss
from contrastive.pairs import Pair
from contrastive.state import State


def fixture():
    rng = np.random.default_rng(12)
    a, b = rng.normal(size=(4,3)), rng.normal(size=(6,2))
    edges = [(0,0),(0,1),(0,2),(1,0),(1,3),(2,4),(3,5),(3,0),(0,0)]
    return [Pair(str(k), 'i'+str(i), 't'+str(j), tuple(a[i]), tuple(b[j])) for k,(i,j) in enumerate(edges)]


def max_error(actual, expected, ar, er):
    errors = [abs(ar['loss']-er['loss']), abs(ar['scale_gradient']-er['scale_gradient'])]
    errors.extend(abs(np.asarray(ar['directional_losses'])-er['directional_losses']))
    for name in ('params', 'm', 'v'):
        errors.extend(float(np.max(np.abs(getattr(actual,name)[k]-getattr(expected,name)[k]))) for k in actual.params)
    errors.extend(float(np.max(np.abs(ar['gradients'][k]-er['gradients'][k]))) for k in actual.params)
    errors.extend(abs(getattr(actual,k)-getattr(expected,k)) for k in ('log_scale','scale_m','scale_v','step'))
    return max(errors)


class Entities(unittest.TestCase):
    def test_three_updates_ownership_empty_shards(self):
        data = fixture()
        s = State.fresh(3,2,5,3)
        ref = s
        owners = {'left': {'i'+str(i): i%2 for i in range(4)},
                  'right': {'t'+str(i): (i+1)%2 for i in range(6)}}
        with EntityTrainer(3) as trainer:
            for counts in ([0,1,8], [5,4,0], [0,0,9]):
                ref, rr = entity_reference(ref, data)
                # Parent must never encode or backpropagate in distributed mode.
                with patch('contrastive.entities.encode', side_effect=AssertionError('parent encode')), patch('contrastive.entities.pullback', side_effect=AssertionError('parent backward')):
                    s, dr = trainer.step(s, data, counts, owners=owners)
                self.assertLessEqual(max_error(s,ref,dr,rr),1e-11)
                self.assertEqual(len(set(dr['worker_pids'])),3)
                self.assertNotIn(os.getpid(),dr['worker_pids'])
                for side in owners:
                    observed = {identity: rank for rank, part in enumerate(dr['encoded_ids']) for identity in part[side]}
                    self.assertEqual(observed,owners[side])
                    self.assertEqual(sum(len(p[side]) for p in dr['encoded_ids']),len(owners[side]))

    def test_disjoint_tower_owners(self):
        data=fixture(); s=State.fresh(3,2,5,3)
        owners={'left': {'i'+str(i):2 for i in range(4)},
                'right': {'t'+str(i):0 for i in range(6)}}
        with EntityTrainer(3) as trainer:
            actual, ar=trainer.step(s,data,[9,0,0],owners=owners)
        expected, er=entity_reference(s,data)
        self.assertLessEqual(max_error(actual,expected,ar,er),1e-11)
        self.assertEqual(ar['encoded_ids'][0]['left'],[])
        self.assertEqual(ar['encoded_ids'][1],{'left':[],'right':[]})
        self.assertEqual(ar['encoded_ids'][2]['right'],[])

    def test_replay_order_and_conflict_retry(self):
        data = fixture(); s = State.fresh(3,2,5,3)
        with EntityTrainer(3) as trainer:
            expected, er = trainer.step(s,data)
            replay = list(reversed(data + [replace(data[0],occurrence='new')]*3))
            actual, ar = trainer.step(s,replay,[1,0,len(replay)-1])
            self.assertLessEqual(max_error(actual,expected,ar,er),1e-11)
            before = expected.fingerprint()
            for side in ('left','right'):
                bad = data + [replace(data[0], **{side: tuple(x+1 for x in getattr(data[0],side))})]
                with self.assertRaisesRegex(ValueError,'conflicting entity'):
                    trainer.step(expected,bad)
                self.assertEqual(expected.fingerprint(),before)
            retry, rr = trainer.step(expected,data)
            ref, er = entity_reference(expected,data)
            self.assertLessEqual(max_error(retry,ref,rr,er),1e-11)

    def test_failure_atomic_retry_and_empty(self):
        data = fixture(); s = State.fresh(3,2,5,3); before=s.fingerprint()
        with EntityTrainer(3,timeout=5) as trainer:
            with self.assertRaises(RuntimeError):trainer.step(s,data,crash_rank=1)
            self.assertEqual(s.fingerprint(),before)
            actual, ar=trainer.step(s,data)
            expected, er=entity_reference(s,data)
            self.assertLessEqual(max_error(actual,expected,ar,er),1e-11)
            empty, report=trainer.step(actual,[],[0,0,0])
            self.assertIs(empty,actual); self.assertTrue(report['skipped'])
            with self.assertRaises(ValueError):trainer.step(s,data,owners={'left':{},'right':{}})
            with self.assertRaises(ValueError):trainer.step(s,data,[0,1,0])

    def test_all_parameter_and_scale_finite_differences(self):
        data=fixture(); s=State.fresh(3,2,3,2)
        _, report=entity_reference(s,data)
        for name, p in s.params.items():
            for index in np.ndindex(p.shape):
                old=p[index]
                p[index]=old+1e-6; lp=entity_reference(s,data)[1]['loss']
                p[index]=old-1e-6; lm=entity_reference(s,data)[1]['loss']
                p[index]=old
                self.assertAlmostEqual(report['gradients'][name][index],(lp-lm)/2e-6,delta=2e-8)
        old=s.log_scale
        s.log_scale=old+1e-6; lp=entity_reference(s,data)[1]['loss']
        s.log_scale=old-1e-6; lm=entity_reference(s,data)[1]['loss']
        s.log_scale=old
        self.assertAlmostEqual(report['scale_gradient'],(lp-lm)/2e-6,delta=2e-8)

    def test_equal_positive_weights_and_global_anchor_means(self):
        # Zero logits: directional losses must be log(number of candidates).
        s=State.fresh(3,2,3,2); data=fixture()
        ids, neighbors, _=graph(data,s.params)
        a=np.zeros((4,2)); b=np.zeros((6,2))
        losses,ga,gb,gs=entity_loss(a,b,(np.arange(4),np.arange(6)),neighbors,1.)
        np.testing.assert_allclose(losses,np.log([6,4]),rtol=0,atol=1e-15)
        self.assertEqual(gs,0.)
        # Independent feature finite differences also check nonuniform degrees.
        rng=np.random.default_rng(21); a=rng.normal(size=(4,2));b=rng.normal(size=(6,2))
        ix=(np.arange(4),np.arange(6))
        losses,ga,gb,gs=entity_loss(a,b,ix,neighbors,.2,block=1)
        for arr,g in ((a,ga),(b,gb)):
            for index in np.ndindex(arr.shape):
                old=arr[index];arr[index]=old+1e-6
                lp=sum(entity_loss(a,b,ix,neighbors,.2)[0])/2
                arr[index]=old-1e-6
                lm=sum(entity_loss(a,b,ix,neighbors,.2)[0])/2
                arr[index]=old
                self.assertAlmostEqual(g[index],(lp-lm)/2e-6,delta=2e-8)

if __name__=='__main__':unittest.main()
