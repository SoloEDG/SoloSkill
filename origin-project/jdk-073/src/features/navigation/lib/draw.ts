import type {Colony,Flower} from '../../../shared/document'
import {location} from '../../../shared/geometry'
export function drawMap(ctx:CanvasRenderingContext2D,state:Colony,bearing:number,distance:number) {
  ctx.clearRect(0,0,720,510)
  ctx.fillStyle='#e4ede0';ctx.fillRect(0,0,720,510)
  ctx.strokeStyle='#c1d1bc';ctx.lineWidth=1
  const center={x:360,y:258},scale=.225
  for(let i=1;i<=4;i++){
    ctx.beginPath();ctx.arc(center.x,center.y,i*200*scale,0,Math.PI*2);ctx.stroke()
    ctx.fillStyle='#8a9f86';ctx.font='10px monospace';ctx.fillText(String(i*200)+'m',center.x+7,center.y-i*200*scale-4)
  }
  for(let index=0;index<55;index++){
    const x=(index*127)%710,y=(index*197)%500
    ctx.fillStyle=index%3===0?'#b5cdb0':'#cdddc8'
    ctx.beginPath();ctx.ellipse(x,y,8,15,index,0,Math.PI*2);ctx.fill()
  }
  const point=(angle:number,range:number)=>{
    const p=location(angle,range)
    return {x:center.x+p.x*scale,y:center.y+p.y*scale}
  }
  const flower=(f:Flower)=>{
    const p=point(f.bearing,f.distance)
    for(let i=0;i<5;i++){
      ctx.fillStyle=f.nectar>0?f.color:'#a9ada1'
      ctx.beginPath();ctx.arc(p.x+Math.sin(i*Math.PI*.4)*8,p.y+Math.cos(i*Math.PI*.4)*8,7,0,Math.PI*2);ctx.fill()
    }
    ctx.fillStyle='#f3d37d';ctx.beginPath();ctx.arc(p.x,p.y,5,0,Math.PI*2);ctx.fill()
    ctx.textAlign='center';ctx.fillStyle='#455d43';ctx.font='12px sans-serif';ctx.fillText(f.name,p.x,p.y+30)
  }
  state.flowers.filter(f=>f.verified).forEach(flower)
  const target=point(bearing,distance)
  ctx.strokeStyle='#9b8134';ctx.lineWidth=1.5;ctx.setLineDash([5,5]);ctx.beginPath();ctx.moveTo(center.x,center.y);ctx.lineTo(target.x,target.y);ctx.stroke();ctx.setLineDash([])
  ctx.strokeRect(target.x-6,target.y-6,12,12)
  ctx.fillStyle='#46654e';ctx.font='bold 12px monospace';ctx.textAlign='center';ctx.fillText('N',360,19)
  ctx.fillText('E',695,262);ctx.fillText('S',360,496);ctx.fillText('W',24,262)
  ctx.fillStyle='#e6b946';ctx.strokeStyle='#8e6a2c';ctx.lineWidth=2;ctx.beginPath()
  for(let i=0;i<6;i++){const a=Math.PI/3*i;const x=center.x+19*Math.cos(a),y=center.y+19*Math.sin(a);if(i)ctx.lineTo(x,y);else ctx.moveTo(x,y)}
  ctx.closePath();ctx.fill();ctx.stroke()
  ctx.fillStyle='#69502a';ctx.font='bold 11px sans-serif';ctx.fillText('巢',center.x,center.y+4)
  if(state.flight){
    const f=state.flight
    const returnDuration=f.duration-f.outward-2
    const ratio=f.elapsed<f.outward?f.elapsed/f.outward:f.elapsed<f.outward+2?1:Math.max(0,(f.duration-f.elapsed)/returnDuration)
    const pos=point(f.bearing,f.distance*ratio)
    ctx.fillStyle='#332e25';ctx.beginPath();ctx.ellipse(pos.x,pos.y,7,4,f.bearing*Math.PI/180,0,Math.PI*2);ctx.fill()
    ctx.fillStyle='#f1cf62';ctx.beginPath();ctx.arc(pos.x,pos.y,3,0,Math.PI*2);ctx.fill()
  }
}
