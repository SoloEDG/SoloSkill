import type {Mirror} from '../../../shared/document'
export function drawPlacement(ctx:CanvasRenderingContext2D,mirror:Mirror,pixels:number,mm:number) {
 const unit=pixels/mm,cx=(mirror.x+mm/2)*unit,cy=(mirror.y+mm/2)*unit
 ctx.save();ctx.strokeStyle='#667184';ctx.lineWidth=1;ctx.setLineDash([6,5])
 ctx.beginPath();ctx.arc(cx,cy,mirror.radius*unit,0,Math.PI*2);ctx.stroke();ctx.setLineDash([])
 ctx.beginPath();ctx.moveTo(cx-9,cy);ctx.lineTo(cx+9,cy);ctx.moveTo(cx,cy-9);ctx.lineTo(cx,cy+9);ctx.stroke()
 ctx.font='11px monospace';ctx.fillStyle='#667184';ctx.textAlign='center';ctx.fillText('放镜中心',cx,cy+mirror.radius*unit+17)
 ctx.restore()
}
