import {useEffect,useRef} from 'react'
import type {Timber} from '../../../shared/document'
import {drawWood,measureStroke,pickRing} from '../lib/wood'
export function TracingDesk({sample,index,select,damage,missing,width}:{sample:Timber;index:number;select:(index:number)=>void;damage:()=>void;missing:()=>void;width:(value:number,index?:number)=>void}) {
  const canvas=useRef<HTMLCanvasElement>(null)
  const stroke=useRef<number|null>(null)
  const relative=(event:React.PointerEvent<HTMLCanvasElement>)=>{
    const box=event.currentTarget.getBoundingClientRect()
    return (event.clientX-box.left)/box.width
  }
  useEffect(()=>{const ctx=canvas.current?.getContext('2d');if(ctx)drawWood(ctx,sample,index)},[sample,index])
  return <section className="tracing"><div className="sectionHead"><h2>年轮描绘 <span>{sample.id} · {sample.name}</span></h2><small>点选定位 · 拖出一轮宽度</small></div>
    <canvas ref={canvas} width="820" height="210" role="img" aria-label="可描绘的木材年轮" onPointerDown={event=>{stroke.current=relative(event);event.currentTarget.setPointerCapture(event.pointerId)}}
      onPointerCancel={()=>stroke.current=null} onPointerUp={event=>{
        const start=stroke.current
        if(start===null)return
        stroke.current=null
        const end=relative(event)
        const ring=pickRing(sample,(start+end)/2)
        select(ring)
        if(Math.abs(start-end)>.006)width(measureStroke(sample,start,end),ring)
      }}/>
    <div className="traceControls"><label>年轮 <select aria-label="选中年轮" value={index} onChange={e=>select(+e.target.value)}>{sample.rings.map((_,i)=><option key={i} value={i}>第 {i+1} 轮</option>)}</select></label>
      <label>宽度 <input aria-label="年轮宽度" type="number" min=".4" max="6" step=".1" value={Number(sample.rings[index].width.toFixed(2))} onChange={e=>width(+e.target.value)}/> mm</label>
      <button aria-pressed={sample.rings[index].damage} onClick={damage}>{sample.rings[index].damage?'取消损伤':'标为损伤'}</button>
      <button aria-pressed={sample.missingAfter.includes(index)} disabled={sample.fixed||index===sample.rings.length-1} onClick={missing}>{sample.missingAfter.includes(index)?'移除缺轮':'此轮之后缺一年'}</button>
    </div>
  </section>
}
