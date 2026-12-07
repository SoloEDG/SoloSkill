import {useEffect,useRef,useState} from 'react'
import type {Pose,RouteStep} from '../../../shared/document'
import {drawBand} from '../lib/drawBand'
import {boxes,columns,gates} from '../model/map'
export function BandMap({pose,route,delivered}:{pose:Pose;route:RouteStep[];delivered:string[]}) {
  const canvas=useRef<HTMLCanvasElement>(null)
  const [angle,setAngle]=useState(-28)
  useEffect(()=>{
    const context=canvas.current?.getContext('2d')
    if(context) drawBand(context,pose,route,delivered,angle*Math.PI/180)
  },[pose,route,delivered,angle])
  return <section className="map"><div className="mapTitle"><span>海岬环带</span><span className="seam">紫色 · 扭转接缝</span></div>
    <canvas ref={canvas} width={880} height={490} role="img" aria-label="三车道莫比乌斯带路线图"/>
    <label className="viewSlide">观察角 <input aria-label="观察角" type="range" min="-180" max="180" value={angle} onChange={e=>setAngle(+e.target.value)}/></label>
    <div className="plan" aria-label="环带分区图">
      <span>车道</span>{Array.from({length:columns},(_,index)=><span key={index}>{String(index+1).padStart(2,'0')}</span>)}
      {([-1,0,1] as const).map(lane=><div className="planRow" key={lane}><span>{['外','中','内'][lane+1]}</span>
        {Array.from({length:columns},(_,column)=>{
          const box=boxes.find(item=>item.column===column&&item.lane===lane)
          const gate=gates.find(item=>item.from===column&&item.lane===lane)
          const here=pose.column===column&&pose.lane===lane
          const marker=box?(delivered.includes(box.id)?'✓':box.id):gate?'›':'·'
          return <span key={column} data-here={here} className={column===0||column===11?'edge':''} style={box?{color:box.color}:undefined}>{here?(pose.facing===1?'▲':'▼'):marker}</span>
        })}
      </div>)}
    </div>
  </section>
}
