import sys,json,time,statistics
from fractions import Fraction as F
from pathlib import Path
a=Path(__file__).resolve().parent
sys.path.insert(0,str(a.parents[1]/'adc-019'))
from gaussian import posterior
# Two observers share one calibration offset with unit prior variance.
aug=posterior([[3.,2.],[2.,3.]],[2.,2.])
marginal=posterior([[5/3]],[2/3])
local=posterior([[2.]],[1.])
def exact_transform():
    # Final composed affine transform is x -> x+1. Intermediates exceed float.
    scale=F('1e400');inverse=F('1e-400')
    offset=F('1e400')+1
    for _ in range(100):
        s=scale*inverse
        t=offset-F('1e400')
        assert s==t==1
    return [str(s),str(t)]
clocks=[]
for _ in range(3):
 t=time.perf_counter_ns();out=exact_transform();clocks.append(time.perf_counter_ns()-t)
output={'gen-04':{'augmented_theta_mean':aug['mean'][0],'augmented_theta_variance':aug['covariance'][0][0],
                  'integrated_theta_mean':marginal['mean'][0],'integrated_theta_variance':marginal['covariance'][0][0],
                  'wrong_independent_mean':local['mean'][0],'wrong_independent_variance':local['covariance'][0][0],
                  'scope':'two observations, one common calibration latent, centralized two-route numeric example; no IPC budget'},
        'feature-02':{'exact_composed_transform':out,'clock_ns':clocks,'median_ns':statistics.median(clocks),
                      'scope':'100 rational affine composition/cancellation checks only, no XML parser, no second complete route'}}
(a/'review-subset-revised-probe.json').write_text(json.dumps(output,indent=2))
print(json.dumps(output,indent=2))
