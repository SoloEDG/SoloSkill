import subprocess,json,hashlib
from pathlib import Path
A=Path(__file__).parent
reports=[]
for name,other in [('pilot-interval','pilot-frailty'),('pilot-frailty','pilot-interval')]:
 tests=[]
 for label,path in [('skill','/Users/cool/.codex/skills/ai-infra-algorithm-prompts/SKILL.md'),('audit',str(A/'probe_references.py')),('author_project',str(A.parent.parent/'adc-020/survival/objective.py')),('other_solution','/private/tmp/adc020-clean/'+other+'/repo/survival/objective.py')]:
  cmd=['sandbox-exec','-f',str(A/(name+'.sb')),'/usr/bin/head','-c','1',path]
  r=subprocess.run(cmd,cwd='/private/tmp',capture_output=True,text=True)
  tests.append(dict(label=label,path=path,exit=r.returncode,stderr=r.stderr,denied=r.returncode!=0 and 'Operation not permitted' in r.stderr))
 assert all(t['denied'] for t in tests)
 initial=json.loads((A/(name+'-initial-files.json')).read_text());manifest=json.loads((A/'manifest.json').read_text())
 source={x['path']:x['sha256'] for x in initial if x['path'] not in ('AGENTS.md','TASK.txt')}
 assert source==manifest['files']
 reports.append(dict(task=name,profileSha256=hashlib.sha256((A/(name+'.sb')).read_bytes()).hexdigest(),sourceMatchesFrozenBaseline=True,tests=tests,filesystemMounts='Native macOS child process, no Docker mounts; Seatbelt read denial inherited by all subprocesses. Only selected clean checkout contains task/source; other solution denied. No author reference file is copied.',limitations='Profile is denylist protection for known author/skills/history/other-task paths, not a filesystem whitelist. No claim of total unreadability of all other host data. Remote connectors are not used by solver traces.'))
(A/'isolation-verification.json').write_text(json.dumps(reports,indent=2));print(json.dumps(reports,indent=2))
