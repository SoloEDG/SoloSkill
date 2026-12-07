import type {Trial} from '../../../shared/document'
import {describe} from '../lib/describe'
export function TrialList({trials,selected,select,save,canSave}:{trials:Trial[];selected:number|null;select:(index:number|null)=>void;save:()=>void;canSave:boolean}) {
  return <section className="trials"><div className="sectionHead"><h2>实验对照</h2><button onClick={save} disabled={!canSave}>存为对照</button></div>
    {!trials.length&&<p>保存本次相位曲线，再调整底座或摆数进行对照。</p>}
    {trials.map((trial,index)=><button key={trial.label} aria-pressed={selected===index} onClick={()=>select(selected===index?null:index)}>
      <strong>{trial.label}</strong><small>{describe(trial)}</small>
    </button>)}
  </section>
}
