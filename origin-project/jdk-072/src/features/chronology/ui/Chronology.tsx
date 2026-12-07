import {useRef} from 'react'
import type {Pair,Timber} from '../../../shared/document'
import {ringYear} from '../../samples'
import {firstYear,lastYear} from '../model/place'
export function Chronology({samples,pairs,selected,select,place}:{samples:Timber[];pairs:Pair[];selected:string;select:(id:string)=>void;place:(id:string,year:number)=>void}) {
  const drag=useRef<{id:string;x:number;start:number}|null>(null)
  const span=lastYear-firstYear+1
  return <section className="chronology"><div className="sectionHead"><h2>年代拼接</h2><small>拖动样本，或逐年微调</small></div>
    <div className="timeScale">{Array.from({length:8},(_,i)=><span key={i} style={{left:i*10/span*100+'%'}}>{firstYear+i*10}</span>)}</div>
    {samples.map(sample=><div className="timeRow" key={sample.id}>
      <button aria-label={'选择样本 '+sample.id} className="timeId" onClick={()=>select(sample.id)}>{sample.id}</button>
      <div className="track" data-selected={sample.id===selected} onPointerDown={e=>{if(sample.fixed)return;drag.current={id:sample.id,x:e.clientX,start:sample.start};e.currentTarget.setPointerCapture(e.pointerId)}} onPointerMove={e=>{if(!drag.current||drag.current.id!==sample.id)return;const box=e.currentTarget.getBoundingClientRect();place(sample.id,drag.current.start+Math.round((e.clientX-drag.current.x)/box.width*span))}} onPointerUp={()=>drag.current=null} onPointerCancel={()=>drag.current=null}>
        {sample.rings.map((ring,index)=>{const year=ringYear(sample,index);const bad=pairs.some(p=>(p.a===sample.id||p.b===sample.id)&&p.conflicts.includes(year));return <div key={index} className={'yearCell'+(bad?' conflict':'')+(ring.damage?' damage':'')} style={{left:(year-firstYear)/span*100+'%',width:100/span+'%',height:22+ring.width*5,background:sample.color}} title={year+' 年 · '+ring.width.toFixed(2)+' mm'}/>})}
      </div>
      <div className="nudge"><button aria-label={sample.id+' 提前一年'} disabled={sample.fixed} onClick={()=>place(sample.id,sample.start-1)}>−</button><input aria-label={sample.id+' 起始年份'} type="number" min="1170" max="1208" value={sample.start} disabled={sample.fixed} onChange={e=>place(sample.id,+e.target.value)}/><button aria-label={sample.id+' 推后一年'} disabled={sample.fixed} onClick={()=>place(sample.id,sample.start+1)}>＋</button></div>
    </div>)}
    <p className="timelineHint">虚线纹理为损伤轮，红边为不一致年份；空隙代表标记的缺失年。</p>
  </section>
}
