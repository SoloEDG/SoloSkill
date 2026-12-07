import type {Drawing} from '../../../shared/document'
export function drawOriginal(ctx:CanvasRenderingContext2D,drawing:Drawing,size=300) {
 ctx.clearRect(0,0,size,size)
 ctx.fillStyle='#fffef8';ctx.fillRect(0,0,size,size)
 ctx.save();ctx.scale(size/300,size/300);ctx.translate(150,150)
 if(drawing.preset==='orbit') {
  for(let i=5;i>=1;i--){
   ctx.strokeStyle=i%2?'#176a7c':'#e9694b';ctx.lineWidth=9
   ctx.beginPath();ctx.ellipse(0,0,19*i,19*i,0,0,Math.PI*2);ctx.stroke()
  }
  ctx.fillStyle='#242c4c';ctx.beginPath();ctx.arc(0,0,12,0,Math.PI*2);ctx.fill()
 } else if(drawing.preset==='bird') {
  ctx.fillStyle='#176a7c';ctx.beginPath();ctx.moveTo(-115,-45);ctx.bezierCurveTo(-75,-130,-15,-80,0,-20);ctx.bezierCurveTo(45,-125,120,-95,114,-20);ctx.bezierCurveTo(60,-55,42,5,8,64);ctx.lineTo(-18,105);ctx.lineTo(-28,44);ctx.bezierCurveTo(-50,-8,-75,-10,-115,-45);ctx.fill()
  ctx.fillStyle='#e9694b';ctx.beginPath();ctx.arc(85,72,24,0,Math.PI*2);ctx.fill()
 } else {
  ctx.fillStyle='#242c4c';ctx.font='bold 112px serif';ctx.textAlign='center';ctx.fillText('镜',0,18)
  ctx.fillStyle='#e9694b';ctx.font='bold 23px sans-serif';ctx.fillText('M I R R O R',0,65)
 }
 ctx.translate(-150,-150)
 for(const stroke of drawing.strokes) {
  ctx.strokeStyle=stroke.color;ctx.lineWidth=stroke.width;ctx.lineJoin='round';ctx.lineCap='round';ctx.beginPath()
  stroke.points.forEach((point,i)=>i?ctx.lineTo(point.x,point.y):ctx.moveTo(point.x,point.y))
  ctx.stroke()
 }
 ctx.restore()
}
