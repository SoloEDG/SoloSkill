import type {Point,World} from '../../../shared/world'
import {equal} from '../../../shared/world'
import {allCells,destination,gate,plates} from '../../map'
import {depthOrder,project,type Projected} from '../model/project'
function path(ctx:CanvasRenderingContext2D,points:Projected[],color:string,line:string) {
  ctx.beginPath()
  points.forEach((p,i)=>i?ctx.lineTo(p.x,p.y):ctx.moveTo(p.x,p.y))
  ctx.closePath();ctx.fillStyle=color;ctx.fill();ctx.strokeStyle=line;ctx.lineWidth=1.2;ctx.stroke()
}
function label(ctx:CanvasRenderingContext2D,p:Projected,text:string,color:string) {
  ctx.fillStyle=color;ctx.beginPath();ctx.roundRect(p.x-12,p.y-25,24,22,4);ctx.fill()
  ctx.font='bold 13px monospace';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillStyle='#111123';ctx.fillText(text,p.x,p.y-14)
}
export function drawSlice(ctx:CanvasRenderingContext2D,w:number,angle:number,frame:World) {
  ctx.clearRect(0,0,736,404)
  for(const cell of allCells(w).sort((a,b)=>depthOrder(a,angle)-depthOrder(b,angle))) {
    const p=project(cell,angle)
    const at=(x:number,y:number)=>project({...cell,x:cell.x+x,y:cell.y+y},angle)
    const corners=[at(-.44,-.44),at(.44,-.44),at(.44,.44),at(-.44,.44)]
    const plate=plates.findIndex(plate=>equal(cell,plate.position))
    const isGate=equal(cell,gate)
    const player=equal(cell,frame.player)
    const color=player?'#6cc8bb':plate>=0?(frame.plates[plate]?'#58888a':'#6b5898'):isGate?(frame.plates.every(Boolean)?'#527977':'#9f546d'):cell.z===1?'#524c81':'#353659'
    const drop=(v:Projected)=>({...v,y:v.y+13})
    path(ctx,[corners[2],corners[3],drop(corners[3]),drop(corners[2])],'#252846','#4b4f75')
    path(ctx,[corners[1],corners[2],drop(corners[2]),drop(corners[1])],'#1c2946','#4b4f75')
    path(ctx,corners,color,player?'#93ebda':'#5c638d')
    if(cartHere(cell,frame)) label(ctx,p,'▣','#eaca94')
    if(player)label(ctx,{...p,y:p.y-14},frame.holding?'◆':'●','#93ebda')
    else if(plate>=0)label(ctx,p,String(plate+1),plates[plate].color)
    else if(isGate)label(ctx,p,frame.plates.every(Boolean)?'→':'×','#ffbfce')
    else if(equal(cell,destination))label(ctx,p,'◎','#ffcfaa')
  }
}
function cartHere(cell:Point,frame:World) {
  return !frame.holding&&equal(cell,frame.cargo)
}
