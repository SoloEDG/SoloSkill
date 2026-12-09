import json
import platform
import statistics
import subprocess
from pathlib import Path

root = Path('/Users/cool/work/self-project/solo/SoloSkill/origin-project')
exe = root / 'adc-008/native/service'
audit = Path(__file__).resolve().parent
runs = []
for trace in ('burst', 'sparse'):
    for batch in (1, 16):
        for repeat in range(5):
            command = [str(exe), '--mode', 'replay', '--trace', trace, '--batch', str(batch), '--summary-only']
            result = subprocess.run(command, capture_output=True, text=True)
            if result.returncode:
                raise RuntimeError((command, result.returncode, result.stderr))
            runs.append({'trace': trace, 'batch': batch, 'repeat': repeat + 1, 'command': command,
                         'exitCode': result.returncode, 'report': json.loads(result.stdout)})
(audit / 'service-replay-raw.json').write_text(json.dumps({'environment': platform.platform(), 'runs': runs}, indent=2) + '\n')
summary = []
for trace in ('burst', 'sparse'):
    for batch in (1, 16):
        reports = [run['report'] for run in runs if run['trace'] == trace and run['batch'] == batch]
        summary.append({
            'trace': trace, 'batch': batch, 'processRepeats': len(reports), 'verified': False,
            'p95MedianMs': statistics.median(report['p95LatencyMs'] for report in reports),
            'p95RangeMs': [min(report['p95LatencyMs'] for report in reports), max(report['p95LatencyMs'] for report in reports)],
            'throughputMedianPerSecond': statistics.median(report['throughputPerSecond'] for report in reports),
            'completedAll': all(report['completed'] == (128 if trace == 'burst' else 20) for report in reports),
            'rejectedAllZero': all(report['rejected'] == 0 for report in reports),
            'modelSha256': sorted(set(report['modelSha256'] for report in reports)),
            'inputSha256': sorted(set(report['inputSha256'] for report in reports)),
            'ownedMetalPeakBytes': sorted(set(report['ownedMetalPeakBytes'] for report in reports)),
            'sampledDevicePeakBytesRange': [min(report['sampledDevicePeakBytes'] for report in reports),
                                            max(report['sampledDevicePeakBytes'] for report in reports)],
            'processPeakRssBytesRange': [min(report['processPeakRssBytes'] for report in reports),
                                         max(report['processPeakRssBytes'] for report in reports)],
        })
(audit / 'service-replay-summary.json').write_text(json.dumps({'summary': summary}, indent=2) + '\n')
verified = []
for trace in ('burst', 'sparse'):
    command = [str(exe), '--mode', 'replay', '--trace', trace, '--batch', '16', '--summary-only', '--verify']
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError((command, result.returncode, result.stderr))
    verified.append({'command': command, 'exitCode': result.returncode, 'report': json.loads(result.stdout)})
(audit / 'service-reference-verified.json').write_text(json.dumps(verified, indent=2) + '\n')
for row in summary:
    print(row['trace'], row['batch'], 'p95 median ms', row['p95MedianMs'],
          'throughput/s', row['throughputMedianPerSecond'], 'owned Metal peak', row['ownedMetalPeakBytes'])
for row in verified:
    print('verified', row['report']['trace'], 'max error', row['report']['maxScaledError'])
