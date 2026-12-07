import type {Pair,Timber} from '../../../shared/document'
import {candidates} from '../model/candidates'
export function Comparison({samples,selected,pairs,place}:{samples:Timber[];selected:Timber;pairs:Pair[];place:(year:number)=>void}) {
  return <section className="comparison"><div className="sectionHead"><h2>序列比对</h2><small>宽度归一化 · 至少 5 轮</small></div>
    <div className="pairGrid">{pairs.map(pair=><div key={pair.a+pair.b} className={pair.score!==null&&pair.score>.9?'pair good':'pair'}><b>{pair.a} ↔ {pair.b}</b><strong>{pair.score===null?'—':Math.round(pair.score*100)+'%'}</strong><small>{pair.count} 年可比 · {pair.conflicts.length} 处矛盾</small></div>)}</div>
    <div className="suggestions"><span>{selected.fixed?'A 为已定年锚点':selected.id+' 的试排位置'}</span>{candidates(samples,selected).map(candidate=><button key={candidate.start} onClick={()=>place(candidate.start)}>{candidate.start} 年 <small>{Math.round(candidate.score*100)}%</small></button>)}</div>
  </section>
}
