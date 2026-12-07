import {useEffect,useRef} from 'react'
import type {Crystal} from '../../../shared/document'
import {details} from '../model/details'
import {drawLoupe} from '../lib/loupe'
export function LocalPanel({state,selected}:{state:Crystal;selected:number}) {
  const canvas=useRef<HTMLCanvasElement>(null)
  const data=details(state,selected)
  useEffect(()=>{
    const ctx=canvas.current?.getContext('2d')
    if(ctx)drawLoupe(ctx,state,selected)
  },[state,selected])
  return <section className="local"><div className="sectionHead"><h2>局部观察</h2><span>q {data.q} / r {data.r}</span></div>
    <canvas ref={canvas} width={250} height={180} role="img" aria-label="选区放大图"/>
    <dl><div><dt>状态</dt><dd>{data.frozen?'已结晶':'水汽'}</dd></div>
      <div><dt>水汽浓度</dt><dd>{data.vapor.toFixed(3)}</dd></div>
      <div><dt>边界沉积</dt><dd>{data.deposit.toFixed(3)}</dd></div>
      <div><dt>邻接晶格</dt><dd>{data.connected} / 6</dd></div>
    </dl>
  </section>
}
