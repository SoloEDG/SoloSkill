import type {Crystal} from '../../../shared/document'
import {cells,radius} from '../../nucleus'
export const scale=7.1
export function position(q:number,r:number,size=scale) {
  return {x:280+(q+r/2)*size,y:255+r*Math.sqrt(3)/2*size}
}
function hex(ctx:CanvasRenderingContext2D,x:number,y:number,color:string,size:number) {
  ctx.fillStyle=color;ctx.beginPath()
  for(let i=0;i<6;i++){
    const angle=(i*60+30)*Math.PI/180
    const xx=x+size*Math.cos(angle),yy=y+size*Math.sin(angle)
    if(i===0)ctx.moveTo(xx,yy);else ctx.lineTo(xx,yy)
  }
  ctx.closePath();ctx.fill()
}
export function drawCrystal(ctx:CanvasRenderingContext2D,state:Crystal,selected:number|null,showVapor:boolean) {
  ctx.clearRect(0,0,560,510)
  ctx.strokeStyle='#3a5368';ctx.lineWidth=1
  ctx.beginPath();ctx.arc(280,255,radius*scale+7,0,Math.PI*2);ctx.stroke()
  cells.forEach((cell,id)=>{
    const p=position(cell.q,cell.r)
    if(state.frozen[id]) {
      const age=Math.min(1,(state.tick-state.birth[id])/260)
      hex(ctx,p.x,p.y,`hsl(${183+age*22},${65-age*20}%,${86-age*15}%)`,scale*.58)
    }else if(showVapor) {
      const opacity=Math.min(.45,state.vapor[id]*.4)
      hex(ctx,p.x,p.y,`rgba(72,147,190,${opacity})`,scale*.55)
    }
  })
  if(selected!==null) {
    const p=position(cells[selected].q,cells[selected].r)
    ctx.strokeStyle='#f5c59c';ctx.lineWidth=1.8;ctx.beginPath();ctx.arc(p.x,p.y,9,0,Math.PI*2);ctx.stroke()
  }
}
