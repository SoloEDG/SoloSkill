import type {Crystal} from '../../../shared/document'
import {cells,indexOf} from '../../nucleus'
export function drawLoupe(ctx:CanvasRenderingContext2D,state:Crystal,id:number) {
  ctx.clearRect(0,0,250,180)
  const origin=cells[id]
  for(let dq=-4;dq<=4;dq++)for(let dr=-3;dr<=3;dr++){
    const target=indexOf(origin.q+dq,origin.r+dr)
    if(target===undefined)continue
    const x=125+(dq+dr/2)*24, y=90+dr*20.8
    ctx.fillStyle=state.frozen[target]?'#b9eced':`rgba(72,147,190,${.10+state.vapor[target]*.45})`
    ctx.beginPath();ctx.arc(x,y,10,0,Math.PI*2);ctx.fill()
  }
  ctx.strokeStyle='#eebf96';ctx.lineWidth=2;ctx.beginPath();ctx.arc(125,90,12,0,Math.PI*2);ctx.stroke()
}
