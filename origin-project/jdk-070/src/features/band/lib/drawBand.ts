import type {Pose, RouteStep} from '../../../shared/document'
import {boxes, columns, gates} from '../model/map'
import {project, type Point} from './projection'

function polygon(ctx:CanvasRenderingContext2D,points:Point[],color:string) {
  ctx.beginPath()
  points.forEach((p,i)=>i?ctx.lineTo(p.x,p.y):ctx.moveTo(p.x,p.y))
  ctx.closePath()
  ctx.fillStyle=color
  ctx.fill()
  ctx.strokeStyle='#273554'
  ctx.lineWidth=0.45
  ctx.stroke()
}

export function drawBand(ctx:CanvasRenderingContext2D,pose:Pose,route:RouteStep[],delivered:string[],angle:number) {
  ctx.clearRect(0,0,880,490)
  const at = (column:number,cross:number)=>project(column,cross,columns,angle)
  const mesh = Array.from({length:144},(_,index)=>{
    const column=index/12, next=(index+1)/12
    const points=[at(column,-.72),at(next,-.72),at(next,.72),at(column,.72)]
    return {index,column,next,points,depth:points.reduce((sum,p)=>sum+p.z,0)}
  }).sort((a,b)=>a.depth-b.depth)
  const routeAt=(p:Pose)=>at(p.column+.5,p.lane*.45)
  const visited = new Set(route.map(s=>s.to.column+':'+s.to.lane))
  for (const slice of mesh) {
    const {column,next,index,points}=slice
    const highlight=index<4 || index>=140
    polygon(ctx,points,highlight?'#d894fa':index%12<6?'#4675a5':'#3d6696')
    for(const lane of [-1,0,1]){
      const position=lane*.45
      const stripe=[at(column,position-.195),at(next,position-.195),at(next,position+.195),at(column,position+.195)]
      const seen=visited.has(Math.floor(column)+':'+lane)
      polygon(ctx,stripe,highlight?'#ca91e8':seen?'#79b8a8':lane===0?'#6ea6c2':'#5484ad')
    }
  }
  for (const step of route) {
    if (step.seam || step.action==='mail' || step.message) continue
    const a=routeAt(step.from), b=routeAt(step.to)
    ctx.strokeStyle='#b5f6da';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke()
  }
  const pin=(p:Point,label:string,color:string)=>{
    ctx.strokeStyle=color;ctx.lineWidth=1.5;ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(p.x,p.y-24);ctx.stroke()
    ctx.fillStyle=color;ctx.beginPath();ctx.arc(p.x,p.y-27,11,0,Math.PI*2);ctx.fill()
    ctx.fillStyle='#14233b';ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='bold 11px monospace';ctx.fillText(label,p.x,p.y-27)
  }
  for(const box of boxes) pin(routeAt(box),delivered.includes(box.id)?'✓':box.id,box.color)
  for(const gate of gates) pin(at(gate.to,gate.lane*.45),'›','#aaccfa')
  pin(routeAt(pose),pose.facing===1?'▲':'▼','#b5f6da')
}
