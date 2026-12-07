import type {Dance} from '../../../shared/document'
import {wagglePoint} from './decode'
export function drawDance(ctx:CanvasRenderingContext2D,dance:Dance,progress:number) {
  ctx.clearRect(0,0,320,240)
  ctx.strokeStyle='#dec99c'
  ctx.lineWidth=1
  for(let y=0;y<270;y+=27) for(let x=-10;x<350;x+=31){
    const cx=x+(Math.round(y/27)%2)*15.5
    ctx.beginPath()
    for(let i=0;i<6;i++){
      const a=i*Math.PI/3
      const px=cx+18*Math.cos(a),py=y+18*Math.sin(a)
      if(i)ctx.lineTo(px,py);else ctx.moveTo(px,py)
    }
    ctx.closePath();ctx.stroke()
  }
  ctx.save();ctx.translate(160,130)
  ctx.rotate(dance.angle*Math.PI/180)
  ctx.strokeStyle='#a6732e';ctx.lineWidth=2.5
  ctx.beginPath()
  for(let i=0;i<=100;i++){
    const p=wagglePoint(i/100)
    if(i)ctx.lineTo(p.x,p.y);else ctx.moveTo(p.x,p.y)
  }
  ctx.stroke()
  const p=wagglePoint(progress)
  ctx.translate(p.x+(progress<.4?Math.sin(progress*180)*4:0),p.y);ctx.rotate(p.heading)
  ctx.fillStyle='#fff8ddbb';ctx.beginPath();ctx.ellipse(-10,0,9,15,-.5,0,Math.PI*2);ctx.ellipse(10,0,9,15,.5,0,Math.PI*2);ctx.fill()
  ctx.fillStyle='#d4a52a';ctx.beginPath();ctx.ellipse(0,0,8,15,0,0,Math.PI*2);ctx.fill()
  ctx.strokeStyle='#3a392b';ctx.lineWidth=4
  for(const y of [-5,3,9]){ctx.beginPath();ctx.moveTo(-6,y);ctx.lineTo(6,y);ctx.stroke()}
  ctx.fillStyle='#393b29';ctx.beginPath();ctx.arc(0,-15,6,0,Math.PI*2);ctx.fill()
  ctx.restore()
  ctx.fillStyle='#74562d';ctx.font='12px sans-serif';ctx.textAlign='center';ctx.fillText('↑ 重力向上 / 太阳参照',160,20)
  if(dance.yield<=0){ctx.fillStyle='#faf2dfe8';ctx.fillRect(30,70,260,90);ctx.fillStyle='#795943';ctx.fillText('蜜源枯竭 · 不再摇摆招募',160,115)}
}
