import {useEffect,useRef} from 'react'
import type {Frame,Pendulum} from '../../../shared/document'
import {drawInstruments} from '../lib/draw'
export function RigView({frame,items}:{frame:Frame;items:Pendulum[]}) {
  const canvas=useRef<HTMLCanvasElement>(null)
  useEffect(()=>{
    const ctx=canvas.current?.getContext('2d')
    if(ctx) drawInstruments(ctx,frame,items)
  },[frame,items])
  return <section className="rig">
    <div className="sectionHead"><h2>联动模拟</h2><div className="rigData"><span>{frame.time.toFixed(2)} s</span><span>底座 <b data-displacement={frame.x}>{(frame.x*1000).toFixed(1)} mm</b></span></div></div>
    <canvas ref={canvas} width={840} height={365} role="img" aria-label="节拍器与共用底座动画"/>
  </section>
}
