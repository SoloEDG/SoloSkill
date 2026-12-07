import {useEffect,useRef} from 'react'
import type {Colony} from '../../../shared/document'
import {drawMap} from '../lib/draw'
export function FieldMap({state,bearing,distance}:{state:Colony;bearing:number;distance:number}) {
  const canvas=useRef<HTMLCanvasElement>(null)
  useEffect(()=>{
    const context=canvas.current?.getContext('2d')
    if(context)drawMap(context,state,bearing,distance)
  },[state,bearing,distance])
  return <section className="fieldMap"><div className="mapHeader"><h2>外出导航</h2><span>方框为推测落点 · 实测后显现花源</span></div>
    <canvas ref={canvas} width={720} height={510} aria-label="蜂巢周边采集导航图" role="img"/>
  </section>
}
