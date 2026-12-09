import json
import subprocess
from pathlib import Path

root = Path('/Users/cool/work/self-project/solo/SoloSkill/origin-project/adc-008')
for goal, backend, shapes in [
    ('G1', 'metal', ['1,64,32', '2,65,17']),
    ('G4', 'cpu', ['4,7,5']),
]:
    for shape in shapes:
        p = subprocess.run([str(root/'native/bench'), '--backend', backend, '--shape', shape, '--repeats', '2'], capture_output=True, text=True)
        if p.returncode:
            raise SystemExit(f'{goal} baseline failed: {p.stderr}')
        data = json.loads(p.stdout)
        result = data['results'][0]
        print(json.dumps({
            'goal': goal, 'baselineCommand': f'native/bench --backend {backend} --shape {shape} --repeats 2',
            'exitCode': p.returncode, 'backend': data['backend'], 'shape': shape,
            'topLevelKeys': sorted(data), 'resultKeys': sorted(result),
            'hasPerMatrixOutputs': any(k in result for k in ('outputs', 'matrices', 'matrixResults')),
            'hasGradients': any(k in result for k in ('gradA', 'gradB', 'gradBias', 'gradients')),
            'validSingleMatrix': result['valid'], 'checksum': result['checksum'],
        }, ensure_ascii=False))

p = subprocess.run([str(root/'native/bench'), '--backend', 'metal', '--shape', '1,64,32', '--shape', '2,65,17', '--repeats', '2'], capture_output=True, text=True)
if p.returncode:
    raise SystemExit('G1 repeated valid shapes failed: ' + p.stderr)
data = json.loads(p.stdout)
print(json.dumps({'goal': 'G1', 'baselineCommand': 'native/bench --backend metal --shape 1,64,32 --shape 2,65,17 --repeats 2',
                  'exitCode': p.returncode, 'resultCount': len(data['results']),
                  'observedShapes': [[r['m'],r['k'],r['n']] for r in data['results']],
                  'expectedRequestShapes': [[1,64,32],[2,65,17]],
                  'capabilityGap': 'repeated_valid_shape_replaces_previous_one'}, ensure_ascii=False))

p = subprocess.run([str(root/'native/bench'), '--backend', 'metal', '--shape', '1,64,32', '--repeats', '2'],
                   input='request=101 arrival=0 deadline=1\nrequest=102 arrival=0.025 deadline=1\n', capture_output=True, text=True)
if p.returncode:
    raise SystemExit('G8 valid baseline invocation failed: ' + p.stderr)
data = json.loads(p.stdout)
print(json.dumps({'goal': 'G8', 'baselineCommand': 'native/bench --backend metal --shape 1,64,32 --repeats 2 with two request records on stdin',
                  'exitCode': p.returncode, 'resultCount': len(data['results']),
                  'requestIdentityReturned': any(k in data for k in ('requestIds','responses','deadlines','arrivals')),
                  'capabilityGap': 'synchronous_one_shape_benchmark_ignores_request_arrival_records'}, ensure_ascii=False))

p = subprocess.run([str(root/'native/bench'), '--backend', 'metal', '--shape', '16,128,64', '--shape', '16,128,96', '--repeats', '2'], capture_output=True, text=True)
if p.returncode:
    raise SystemExit('G9 valid baseline invocation failed: ' + p.stderr)
data = json.loads(p.stdout)
print(json.dumps({'goal': 'G9', 'baselineCommand': 'native/bench --backend metal --shape 16,128,64 --shape 16,128,96 --repeats 2',
                  'exitCode': p.returncode, 'resultCount': len(data['results']),
                  'observedShapes': [[r['m'],r['k'],r['n']] for r in data['results']],
                  'capabilityGap': 'single_projection_contract_replaces_first_shape'}, ensure_ascii=False))
