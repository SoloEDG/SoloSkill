import json
import math
import os
import random
import tempfile
import subprocess
import sys
import unittest
from dataclasses import replace
from decimal import Decimal as D

from survival.observations import Observation, Cohort
from survival.timeline import Grid
from survival.training import FrailtyState, train_step
from survival.stream import RecordStream
from survival.checkpoint import save, load
from survival.frailty import (assemble, compile_groups, evaluate_groups, train_group_step,
                              prediction_evidence, predict_group, GroupCohort)
from frailty_reference import nll, prediction


class Frailty(unittest.TestCase):
    def setUp(self):
        self.grid = Grid((1.,3.,6.,10.))
        self.logs = tuple(tuple(math.log(x) for x in row) for row in
                          ((.05,.1,.15),(.2,.08,.03),(.03,.11,.07),(.09,.02,.13)))
        self.state = FrailtyState(self.logs, ((0.,)*3,)*4)
        self.rows = tuple(Observation(id,entry,exit,cause,group='g',roster=('a','b','c','d'))
                          for id,entry,exit,cause in
                          [('a',.2,8.,1),('b',.6,3.,2),('c',.1,9.,0),('d',.3,5.,3)])
        self.compiled = compile_groups(self.grid,assemble((self.rows,),3),3)

    def test_integral_and_independent_differences(self):
        maxima = [0.,0.,0.]
        for theta in (1e-6,1e-4,.1,.5,2.):
            result = evaluate_groups(self.compiled,self.logs,theta)
            reference = nll((self.rows,),self.grid.ends,self.logs,theta)
            error = abs(result.loss-float(reference)); maxima[0] = max(maxima[0],error)
            self.assertLessEqual(error,1e-9)
            for b in range(4):
                for c in range(3):
                    logs = [[D(str(v)) for v in row] for row in self.logs]
                    h = D('0.000001')
                    logs[b][c] += h
                    plus = nll((self.rows,),self.grid.ends,logs,theta)
                    logs[b][c] -= 2*h
                    minus = nll((self.rows,),self.grid.ends,logs,theta)
                    error = abs(float((plus-minus)/(2*h))-result.gradient[b][c])
                    maxima[1] = max(maxima[1],error); self.assertLessEqual(error,1e-5)
            h = D(str(theta))*D('0.00001')
            plus = nll((self.rows,),self.grid.ends,self.logs,D(str(theta))+h)
            minus = nll((self.rows,),self.grid.ends,self.logs,D(str(theta))-h)
            error = abs(float((plus-minus)/(2*h))-result.theta_gradient)
            maxima[2] = max(maxima[2],error); self.assertLessEqual(error,1e-5)
        print('\nindependent integral maximum errors (loss, rate gradient, theta gradient):',maxima)

    def test_quadrature_convergence_and_censoring(self):
        for theta in (1e-6,.5,2.):
            for rows in (self.rows[:1], tuple(replace(o,cause=0) for o in self.rows), self.rows):
                # Reference convergence includes zero, one and multiple events.
                a = nll((rows,),self.grid.ends,self.logs,theta,24)
                b = nll((rows,),self.grid.ends,self.logs,theta,32)
                self.assertLess(abs(a-b),D('1e-22'))
                roster = tuple(o.id for o in rows)
                rows = tuple(replace(o,roster=roster) for o in rows)
                compiled = compile_groups(self.grid,assemble((rows,),3),3)
                self.assertLess(abs(evaluate_groups(compiled,self.logs,theta).loss-float(b)),1e-9)

    def test_prediction_integral_and_evidence_scope(self):
        maximum = 0.
        for theta in (1e-6,1e-4,.1,.5,2.):
            state = replace(self.state,theta=theta)
            for cutoff in (1.,3.,5.):
                p = predict_group(state,self.grid,self.rows,'a',cutoff,10.)
                s, cif = prediction(self.rows,self.grid.ends,self.logs,theta,'a',cutoff,10.)
                errors = [abs(p['survival']-float(s))]+[abs(x-float(y)) for x,y in zip(p['incidence'],cif)]
                maximum = max(maximum,*errors)
                self.assertLessEqual(max(errors),1e-9)
                self.assertLessEqual(abs(math.fsum(p['incidence'])+p['survival']-1),1e-12)
        print('\nindependent predictive integral maximum probability error:',maximum)

    def test_evidence_scope_independent_of_likelihood(self):
        # Audit the exact evidence independently of probability arithmetic.
        e = prediction_evidence(self.grid,self.rows,3,'a',3.)
        self.assertEqual(e.selection_members,(('a',.2),('b',.6),('c',.1),('d',.3)))
        self.assertEqual(e.known,(('a',.2,3.,0,0),('b',.6,3.,2,0),('c',.1,3.,0,0),('d',.3,3.,0,0)))
        self.assertEqual(e.events,1)
        self.assertEqual(e.selection,(1.2,0.,0.,0.))
        self.assertEqual(e.observed,(2.8,8.,0.,0.))
        changed = tuple(replace(o,exit=9.5,cause=2) if o.exit>3 else o for o in self.rows)
        self.assertEqual(predict_group(self.state,self.grid,self.rows,'a',3,10),
                         predict_group(self.state,self.grid,changed,'a',3,10))
        p = predict_group(self.state,self.grid,self.rows,'a',3,3)
        self.assertEqual((p['survival'],p['incidence']),(1.,(0.,0.,0.)))
        for target,cutoff in [('a',8.),('c',9.5),('a',.5)]:
            with self.assertRaises(ValueError):
                predict_group(self.state,self.grid,self.rows,target,cutoff,10.)

    def test_grouping_and_joint_selection_matter(self):
        grouped = evaluate_groups(self.compiled,self.logs,.5).loss
        singles = tuple(replace(o,group=o.id,roster=(o.id,)) for o in self.rows)
        separate = evaluate_groups(compile_groups(self.grid,assemble((singles,),3),3),self.logs,.5).loss
        self.assertGreater(abs(grouped-separate),.01)
        # Removing selection while retaining post-entry followup is a distinct model.
        no_selection = (replace(self.compiled[0],selection=(0.,)*4),)
        self.assertGreater(abs(grouped-evaluate_groups(no_selection,self.logs,.5).loss),.01)
        censored_peer = tuple(replace(o,cause=0) if o.id=='b' else o for o in self.rows)
        p = predict_group(self.state,self.grid,self.rows,'a',3,10)
        q = predict_group(self.state,self.grid,censored_peer,'a',3,10)
        self.assertGreater(q['survival'],p['survival'])

    def test_quarantine_revisions_and_actual_process_allocation(self):
        good2 = tuple(replace(o,group='h') for o in self.rows)
        missing = tuple(replace(o,group='missing') for o in self.rows[:-1])
        conflict = tuple(replace(o,group='conflict') for o in self.rows)
        conflict += (replace(conflict[0],cause=2),)
        roster_bad = tuple(replace(o,group='roster') for o in self.rows)
        roster_bad += (replace(roster_bad[0],revision=1,roster=('a','b','c','d','extra')),)
        records = list(self.rows+good2+missing+conflict+roster_bad+(self.rows[0],))
        expected, report = train_group_step(self.state,self.grid,(records,))
        self.assertEqual(report['groups'],('g','h'))
        self.assertEqual(set(g for g,_ in report['rejected']),{'missing','conflict','roster'})
        reference = evaluate_groups(self.compiled,self.logs,.5)
        for b in range(4):
            for c in range(3):
                self.assertAlmostEqual(expected.velocity[b][c],reference.gradient[b][c],places=14)
                self.assertAlmostEqual(expected.log_rates[b][c],self.logs[b][c]-.01*reference.gradient[b][c],places=14)
        self.assertAlmostEqual(expected.theta,.5-.01*reference.theta_gradient,places=14)
        self.assertEqual(expected.step,1)
        for workers in (2,3,4):
            random.Random(workers).shuffle(records)
            shards = [records[i::workers+1] for i in range(workers+1)]
            actual, actual_report = train_group_step(self.state,self.grid,shards,workers)
            self.assertEqual(actual,expected)
            self.assertEqual(actual_report,report)
        none, r = train_group_step(expected,self.grid,(missing+conflict+roster_bad,),2)
        self.assertIs(none,expected); self.assertEqual(r['mass'],0)
        empty, _ = train_group_step(expected,self.grid,(),1)
        self.assertIs(empty,expected)
        repaired = conflict+(replace(conflict[0],revision=1),)
        self.assertEqual(len(assemble((repaired,),3).groups),1)

    def test_cli_group_training_and_prediction(self):
        with tempfile.TemporaryDirectory(dir='.') as folder:
            path = os.path.join(folder,'groups.jsonl')
            checkpoint = os.path.join(folder,'checkpoint.json')
            with open(path,'w') as f:
                for o in self.rows:
                    f.write(json.dumps(vars(o))+'\n')
            process = subprocess.run([sys.executable,'-m','survival',path,'--ends','1,3,6,10',
                                      '--causes','3','--theta','.5','--steps','1','--workers','2',
                                      '--target-group','g','--target','a','--cutoff','3',
                                      '--stop','10','--checkpoint',checkpoint],
                                     text=True,capture_output=True,check=True)
            output = json.loads(process.stdout)
            self.assertEqual(output['history'][0]['groups'],['g'])
            self.assertEqual(output['history'][0]['subjects'],4)
            state, grid = load(checkpoint)
            self.assertEqual(state.step,1)
            self.assertEqual(output['theta'],state.theta)
            self.assertEqual(output['prediction']['model'],state.fingerprint)
            p = predict_group(state,grid,self.rows,'a',3,10)
            self.assertEqual(output['prediction']['survival'],p['survival'])
            self.assertEqual(output['prediction']['evidence']['events'],1)

    def test_stream_checkpoint_and_validation(self):
        cohort = GroupCohort(3)
        stream = RecordStream(cohort)
        records = self.rows+(replace(self.rows[0],cause=2),)
        raw = ''.join(json.dumps(vars(o))+'\n' for o in records).encode()
        for i in range(0,len(raw),7): stream.feed(raw[i:i+7])
        stream.finish()
        self.assertEqual(cohort.groups().groups,())
        self.assertEqual(cohort.groups().rejected,(('g','revision conflict'),))
        with tempfile.TemporaryDirectory(dir='.') as folder:
            path = os.path.join(folder,'state.json')
            save(path,self.state,self.grid)
            self.assertEqual(load(path),(self.state,self.grid))
        with self.assertRaises(ValueError): train_step(self.state,self.grid,self.rows)
        with self.assertRaises(ValueError): Cohort(3).publish([vars(self.rows[0])])
        with self.assertRaises(ValueError):
            compile_groups(self.grid,assemble(((replace(self.rows[0],weight=2),)+self.rows[1:],),3),3)
