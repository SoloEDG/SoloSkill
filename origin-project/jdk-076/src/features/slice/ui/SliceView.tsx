import {useEffect,useRef,useState} from 'react'
import type {World} from '../../../shared/world'
import {depth,width} from '../../map'
import {drawSlice} from '../lib/render'
export function SliceView({w,frame}:{w:number;frame:World}) {
  const [angle,setAngle]=useState(29)
  const canvas=useRef<HTMLCanvasElement>(null)
  useEffect(()=>{
    const ctx=canvas.current?.getContext('2d')
    if(ctx) drawSlice(ctx,w,angle*Math.PI/180,frame)
  },[w,angle,frame])
  return <section className="sliceView"><div className="sectionHead"><h2>三维切片</h2><span>W = {w} · {width} × {depth} × 2</span></div>
    <canvas width={736} height={404} role="img" aria-label={'W '+w+' 的三维切片'} ref={canvas}/>
    <label className="orbit">观察角 <input aria-label="切片观察角" type="range" min="-40" max="50" value={angle} onChange={e=>setAngle(+e.target.value)}/></label>
  </section>
}
