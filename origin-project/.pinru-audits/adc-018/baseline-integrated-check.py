"""One normal CLI check of the frozen learning state across a saved restart."""
import json
from pathlib import Path
import subprocess
import sys
root=Path(__file__).resolve().parents[2]/'adc-018'
audit=Path(__file__).resolve().parent
from importlib.util import spec_from_file_location,module_from_spec
spec=spec_from_file_location('masslab',root/'masslab.py')
mod=module_from_spec(spec);spec.loader.exec_module(mod)
first=json.loads((audit/'model.json').read_text())
expected=mod.step(first,[mod.fixture()])
actual=json.loads(subprocess.check_output([sys.executable,str(root/'masslab.py'),'train',str(audit/'demo.ndjson'),'--model',str(audit/'model.json')],text=True))
assert actual==expected
print(json.dumps({'checkpointResumeExact':True,'iteration':actual['iteration']}))
