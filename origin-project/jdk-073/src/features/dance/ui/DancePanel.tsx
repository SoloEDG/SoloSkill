import {useEffect,useRef,useState} from 'react'
import type {Dance} from '../../../shared/document'
import {drawDance} from '../lib/paint'
import {decode} from '../lib/decode'
export function DancePanel({dance,onDecode}:{dance:Dance;onDecode:(bearing:number,distance:number)=>void}) {
  const canvas=useRef<HTMLCanvasElement>(null)
  const [playing,setPlaying]=useState(()=>!window.matchMedia('(prefers-reduced-motion: reduce)').matches)
  useEffect(()=>{
    let frame=0
    const start=performance.now(),waggle=dance.duration*1000,loop=waggle+1300
    const draw=(now:number)=>{
      const ctx=canvas.current?.getContext('2d')
      const elapsed=(now-start)%loop
      const progress=elapsed<waggle?.4*elapsed/waggle:.4+.6*(elapsed-waggle)/1300
      if(ctx)drawDance(ctx,dance,playing?progress:.2)
      if(playing&&dance.yield>0)frame=requestAnimationFrame(draw)
    }
    draw(start)
    return ()=>cancelAnimationFrame(frame)
  },[dance,playing])
  const signed=dance.angle>180?dance.angle-360:dance.angle
  return <section className="dancePanel"><div className="sectionHead"><h2>舞蹈解读</h2><button onClick={()=>setPlaying(!playing)}>{playing?'暂停观察':'继续观察'}</button></div>
    <canvas ref={canvas} width={320} height={240} aria-label="蜂巢摇摆舞路径" role="img"/>
    <div className="danceMeasures"><span>摇摆角 <b>{signed.toFixed(1)}°</b></span><span>摇摆段 <b>{dance.duration.toFixed(2)} s</b></span></div>
    <p>表演时太阳方位 {dance.sun.toFixed(1)}°。摇摆角加太阳方位即北向方位；每秒对应 500 米。</p>
    <button className="decode" disabled={dance.yield<=0} onClick={()=>{const result=decode(dance);onDecode(result.bearing,result.distance)}}>将解读结果标到地图 ↗</button>
  </section>
}
