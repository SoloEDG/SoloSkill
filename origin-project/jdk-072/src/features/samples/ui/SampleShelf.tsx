import type {Timber} from '../../../shared/document'
import {readableCount,yearSpan} from '../lib/range'
export function SampleShelf({samples,selected,select}:{samples:Timber[];selected:string;select:(id:string)=>void}) {
  return <section className="shelf"><div className="sectionHead"><h2>木材样本</h2><span>山河档案 / 4 件</span></div>
    <div className="sampleList">{samples.map(sample=><button className="sample" key={sample.id} aria-pressed={selected===sample.id} onClick={()=>select(sample.id)}>
      <span className="sampleId" style={{background:sample.color}}>{sample.id}</span>
      <span><b>{sample.name}</b><small>{sample.source}</small><em>{yearSpan(sample).join(' – ')} · {readableCount(sample)} 轮可读</em></span>
      <span className="sampleArrow">{sample.fixed?'锚':'↗'}</span>
    </button>)}</div>
  </section>
}
