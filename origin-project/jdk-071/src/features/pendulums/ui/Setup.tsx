import type {Pendulum} from '../../../shared/document'
export function Setup({items,onChange,add,remove,running}:{items:Pendulum[];onChange:(id:number,key:'bpm'|'phase',value:number)=>void;add:()=>void;remove:(id:number)=>void;running:boolean}) {
  return <section className="setup"><div className="sectionHead"><h2>节拍器配置</h2><button disabled={items.length>=5} onClick={add}>＋ 添加</button></div>
    {items.map((p,index)=><div key={p.id} className="setupRow">
      <strong style={{color:p.color}}>● {String(index+1).padStart(2,'0')}</strong>
      <label><span>节拍 {p.bpm} BPM</span><input aria-label={'节拍器 '+(index+1)+' 节拍'} type="range" min="80" max="144" value={p.bpm} onChange={e=>onChange(p.id,'bpm',+e.target.value)}/></label>
      <label><span>起相 {p.phase}°</span><input aria-label={'节拍器 '+(index+1)+' 起相'} disabled={running} type="range" min="-180" max="180" value={p.phase} onChange={e=>onChange(p.id,'phase',+e.target.value)}/></label>
      <button aria-label={'移除节拍器 '+(index+1)} disabled={items.length<=1} onClick={()=>remove(p.id)}>移除</button>
    </div>)}
  </section>
}
