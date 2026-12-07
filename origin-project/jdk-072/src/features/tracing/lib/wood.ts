import type {Timber} from '../../../shared/document'
export function drawWood(ctx:CanvasRenderingContext2D,sample:Timber,selected:number) {
  const widths=sample.rings.map(ring=>ring.observed)
  const total=widths.reduce((sum,value)=>sum+value,0)
  const scale=760/total
  ctx.clearRect(0,0,820,210)
  ctx.fillStyle='#cfa16a';ctx.fillRect(30,18,760,169)
  let x=30
  widths.forEach((width,index)=>{
    const span=width*scale
    const ring=sample.rings[index]
    const light=58+Math.min(width*3,12)
    const tone=ring.damage?'#a9a08e':`hsl(32 45% ${light}%)`
    const layers=ctx.createLinearGradient(x,0,x+span,0)
    layers.addColorStop(0,'#805737')
    layers.addColorStop(.13,tone)
    layers.addColorStop(.66,tone)
    layers.addColorStop(1,ring.damage?'#82775f':'#a87040')
    ctx.fillStyle=layers
    ctx.fillRect(x,18,span,169)
    drawGrain(ctx,x,span,index,ring.damage)
    ctx.strokeStyle='#6e4829';ctx.lineWidth=1.1
    ctx.beginPath()
    for(let y=18;y<=187;y+=3){const wave=Math.sin(y*.03+index*.3)*2; y===18?ctx.moveTo(x+wave,y):ctx.lineTo(x+wave,y)}
    ctx.stroke()
    if(ring.damage){ctx.strokeStyle='#716b60';ctx.beginPath();ctx.moveTo(x,50);ctx.lineTo(x+span,160);ctx.stroke()}
    if(selected===index){ctx.strokeStyle='#173f36';ctx.lineWidth=3;ctx.strokeRect(x+1,20,span-2,165)}
    if(sample.missingAfter.includes(index)){ctx.fillStyle='#c8473b';ctx.fillRect(x+span-2,18,4,169)}
    ctx.fillStyle='#674326';ctx.font='10px monospace';ctx.textAlign='center';ctx.fillText(String(index+1),x+span/2,203)
    x+=span
  })
}
function drawGrain(ctx:CanvasRenderingContext2D,x:number,span:number,index:number,damaged:boolean) {
  ctx.save()
  ctx.beginPath()
  ctx.rect(x,18,span,169)
  ctx.clip()
  for(let line=1;line<=6;line++){
    const center=x+span*line/7
    ctx.strokeStyle=line%2?'#78472528':'#ffefbd37'
    ctx.lineWidth=line%2?.5:1
    ctx.beginPath()
    ctx.moveTo(center,18)
    ctx.bezierCurveTo(center+Math.sin(index+line)*7,71,center-4,108,center+3,187)
    ctx.stroke()
  }
  if(damaged)for(let speck=0;speck<9;speck++){
    ctx.fillStyle=speck%2?'#4c4135aa':'#76614388'
    ctx.beginPath()
    ctx.ellipse(x+span*((index+speck*17)%31)/31,25+(speck*41+index*5)%154,1.2,2.4,.3,0,2*Math.PI)
    ctx.fill()
  }
  ctx.restore()
}

export function pickRing(sample:Timber,relative:number) {
  const total=sample.rings.reduce((sum,ring)=>sum+ring.observed,0)
  const target=(relative*820-30)/760*total
  let sum=0
  const index=sample.rings.findIndex(ring=>{sum+=ring.observed;return sum>=target})
  return index<0?sample.rings.length-1:index
}

export function measureStroke(sample:Timber,from:number,to:number) {
  const total=sample.rings.reduce((sum,ring)=>sum+ring.observed,0)
  return Math.round(Math.abs(to-from)*820/760*total*100)/100
}
