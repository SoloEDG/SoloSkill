from pathlib import Path
import subprocess,time,sys
A=Path(__file__).resolve().parent
for _ in range(120):
 if subprocess.run(['docker','image','inspect','adc026-native-clean:20261212'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:break
 time.sleep(1)
else:raise RuntimeError('clean native runtime not ready; no solver trial started')
subprocess.run([sys.executable,str(A/'run_isolated.py'),sys.argv[1]],check=True)
