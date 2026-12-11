# coding: utf-8
import sys,json,dataclasses,math,hashlib,pathlib,tarfile
P=pathlib.Path('/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-023');sys.path.insert(0,str(P))
from arl.sampling import Actor
from arl.environment import Process
from arl.model import Policy
from arl.fragments import Fragment,replay
from arl.learner import evaluate
from arl.correction import weights
A=pathlib.Path(__file__).parent
p=Policy();a=Actor(0);b=Actor(0)
f=a.sample(p,3);g=a.sample(p,3);whole=b.sample(p,6)
print(json.dumps({'probe':'fragment-cut','whole_targets':evaluate(p,whole).targets,'piece_targets':evaluate(p,f).targets+evaluate(p,g).targets,'whole_gradient':evaluate(p,whole).gradient,'pieces_gradient':[evaluate(p,x).gradient for x in (f,g)]}))
# Same seed, independent environment mirror: verify actual final observation before auto-reset.
for actor in range(100):
 a=Actor(actor);env=Process(23+actor);obs=env.reset(); found=False
 for k in range(30):
  f=a.sample(p,1);r=f.rows[0];nxt,reward,term,trunc=env.step(r.action)
  if trunc and nxt!=r.next_observation:
   print(json.dumps({'probe':'autoreset','actor':actor,'episode':f.episode,'position':f.start,'final_observation':nxt,'delivered_observation':r.next_observation,'hidden':f.hidden,'row':dataclasses.asdict(r)}));found=True;break
  if term or trunc:obs=env.reset()
 if found:break
try:weights((-.1,),(-1000.,))
except Exception as e:print(json.dumps({'probe':'extreme-logp','type':type(e).__name__,'error':str(e)}))
files=sorted(x for x in P.rglob('*') if x.is_file() and '__pycache__' not in x.parts)
manifest={str(x.relative_to(P)):hashlib.sha256(x.read_bytes()).hexdigest() for x in files}
(A/'baseline-manifest.json').write_text(json.dumps(manifest,indent=2));print('snapshot',hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest())
with tarfile.open(A/'baseline.tar','w') as tar:
 for f in files:tar.add(f,arcname=str(f.relative_to(P)))
