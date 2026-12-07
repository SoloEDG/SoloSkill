import {useEffect,useRef} from 'react'
import type {Pendulum,Sample,Trial} from '../../../shared/document'
import {classify} from '../lib/classify'
import {drawPlot} from '../lib/plot'
export function PhasePlot({samples,items,reference}:{samples:Sample[];items:Pendulum[];reference:Trial|null}) {
  const canvas=useRef<HTMLCanvasElement>(null)
  useEffect(()=>{
    const ctx=canvas.current?.getContext('2d')
    if(ctx) drawPlot(ctx,samples,items,reference)
  },[samples,items,reference])
  return <section className="phase">
    <div className="sectionHead"><div><h2>相位差</h2><small>相对节拍器 01 · 最近 12 秒{reference?' · 虚线为对照':''}</small></div><output role="status">{classify(samples,items.map(item=>item.id))}</output></div>
    <canvas ref={canvas} width={840} height={205} role="img" aria-label="各节拍器相对第一台节拍器的相位曲线"/>
    <div className="legend">{items.slice(1).map((p,i)=><span key={p.id}><i style={{background:p.color}}/>节拍器 {String(i+2).padStart(2,'0')}</span>)}</div>
  </section>
}
