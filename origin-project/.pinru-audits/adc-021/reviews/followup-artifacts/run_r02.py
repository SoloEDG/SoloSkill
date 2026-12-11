import sys,json
sys.path.insert(0,'/work/submitted-R02')
from benchmarks.bounded import run
if __name__=='__main__':
 result=run('/tmp/final-review/r02-acceptance')
 print(json.dumps(result,indent=2))
