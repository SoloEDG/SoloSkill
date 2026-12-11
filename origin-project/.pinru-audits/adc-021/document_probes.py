from pathlib import Path
import sys,json,tempfile,warnings
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'adc-021'))
from contrastive.state import State
from contrastive.checkpoint import save,load
from contrastive.engine import reference
from contrastive.pairs import synthetic

def main():
    rows=[]
    for case in ['log_scale_outside_model_range','negative_scale_second_moment','invalid_adam_beta','incompatible_projection_shape']:
        state=State.fresh(8,6,64,16)
        if case=='log_scale_outside_model_range':state.log_scale=13.
        elif case=='negative_scale_second_moment':state.scale_v=-1.
        elif case=='invalid_adam_beta':state.beta1=1.
        else:
            for name in ('params','m','v'):getattr(state,name)['left_w2']=getattr(state,name)['left_w2'][:32]
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.json';save(path,state)
            restored=load(path)
            result={'case':case,'self_consistent_digest':True,'load_accepted':True}
            with warnings.catch_warnings(record=True) as observed:
                try:reference(restored,synthetic(8,8,6,131));result['continuation']='accepted'
                except Exception as error:result['continuation']='rejected_after_successful_load';result['exception']=type(error).__name__;result['message']=str(error)
            result['warnings']=[str(x.message) for x in observed]
            rows.append(result)
    print(json.dumps({'purpose':'Baseline behavior supporting bug-02 document; no fix and no qualification claim','cases':rows},indent=2))
if __name__=='__main__':main()
