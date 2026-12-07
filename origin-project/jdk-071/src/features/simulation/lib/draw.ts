import type {Frame,Pendulum} from '../../../shared/document'
export function drawInstruments(ctx:CanvasRenderingContext2D,frame:Frame,items:Pendulum[]) {
  ctx.clearRect(0,0,840,365)
  const rect=(x:number,y:number,w:number,h:number,color:string,r=2)=>{
    ctx.fillStyle=color;ctx.beginPath();ctx.roundRect(x,y,w,h,r);ctx.fill()
  }
  const line=(x:number,y:number,xx:number,yy:number,color:string,width:number)=>{
    ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(xx,yy);ctx.stroke()
  }
  const x = Math.max(-42,Math.min(42,frame.x*1550))
  line(60,310,780,310,'#8a95a8',1.4)
  for(let i=60;i<=780;i+=18) line(i,310,i,i%90===60?320:315,'#a1aabb',1)
  ctx.fillStyle='#56677e';ctx.font='12px monospace';ctx.fillText('0',416,337)
  line(420,304,420,321,'#556b85',1.8)
  rect(60+x,285,720,16,'#4b607a',5)
  rect(62+x,286,716,5,'#9aaabe',3)
  const spacing=Math.min(200,635/items.length)
  frame.rotors.forEach((rotor,index)=>{
    const item=items[index]
    const px=420+(index-(items.length-1)/2)*spacing+x, py=248
    ctx.strokeStyle='#758490';ctx.lineWidth=1
    ctx.beginPath();ctx.arc(px,py,145,-2.22,-.92);ctx.stroke()
    for(let tick=-6;tick<=6;tick++){
      const a=tick*.10, r=tick%3===0?138:142
      line(px+Math.sin(a)*r,py-Math.cos(a)*r,px+Math.sin(a)*149,py-Math.cos(a)*149,'#74869d',1)
    }
    const tipX=px+Math.sin(rotor.angle)*125, tipY=py-Math.cos(rotor.angle)*125
    rect(px-31,250,62,35,'#30445d',4)
    rect(px-23,255,46,4,item.color,2)
    line(px,py,tipX,tipY,item.color,5)
    rect(tipX-13,tipY-7,26,14,item.color,4)
    rect(px-5,py-5,10,10,'#172c47',5)
    ctx.fillStyle='#dce5f1';ctx.font='bold 12px monospace';ctx.textAlign='center';ctx.fillText(String(index+1).padStart(2,'0'),px,275)
  })
  ctx.textAlign='left'
}
