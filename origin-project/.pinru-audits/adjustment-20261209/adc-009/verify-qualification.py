#!/usr/bin/env python3
import hashlib
import json
import pathlib

ROOT=pathlib.Path(__file__).resolve().parent
PROJECT=pathlib.Path('/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-009')
def load(name):return json.loads((ROOT/name).read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(PROJECT/'native/queue.hpp')=='de9d68441d57f97c64a9bf3dee3d7a1af48512f820a0b1b322d04f33c9e63553'
assert load('bank-scan.json')['numberedRecordsScanned']==1202
g9=load('g9-matrix.json')['cases'];assert len(g9)==9
assert all(len(case['modes'])==3 and all(len(v['samples'])==5 and all(s['exactOnce'] and s['missing']==0 and s['duplicates']==0 for s in v['samples']) for v in case['modes'].values()) for case in g9)
assert all(case['modes']['mutex-batch']['medianTasksPerSecond']>case['modes']['sharded']['medianTasksPerSecond'] for case in g9)
g1=load('g1-dag-matrix.json')['cases'];assert len(g1)==6
assert all(len(case['modes'])==2 and all(len(v['samples'])==5 and all(s['mismatches']==0 for s in v['samples']) for v in case['modes'].values()) for case in g1)
f2=load('f2-matrix.json')['cases'];assert len(f2)==3
assert all(len(case['modes'])==3 and all(len(v['samples'])==5 and all(s['exactOnce'] and s['missing']==0 and s['duplicates']==0 for s in v['samples']) for v in case['modes'].values()) for case in f2)
goals={c['id']:c for c in load('candidate-goals.json')['candidates']}
assert goals['adc-009-G1']['status']=='rejected' and goals['adc-009-G9']['status']=='rejected'
assert goals['adc-009-F2']['status']=='research-only-pending'
assert all(goals[k]['P6ActualEffectiveToolCalls'] is None for k in ['adc-009-G1','adc-009-G9','adc-009-F2'])
print('PASS bank=1202 G9=135/135 exact-once, strong simple wins=9/9, G1=60/60 reference matches, F2=45/45 exact-once, P6=null')
