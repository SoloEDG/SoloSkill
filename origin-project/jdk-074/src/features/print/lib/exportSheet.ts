import {paperMm,paperPixels,type Mirror,type Viewpoint} from '../../../shared/document'
import {drawPlacement} from '../../mirror'
import {withPhysicalScale} from './pngScale'
import {exportSide,margin,rulerMarks} from '../model/layout'
export function printable(paper:HTMLCanvasElement,mirror:Mirror,view:Viewpoint) {
 const canvas=document.createElement('canvas');canvas.width=exportSide;canvas.height=exportSide
 const ctx=canvas.getContext('2d')!;ctx.fillStyle='#fff';ctx.fillRect(0,0,exportSide,exportSide)
 ctx.save();ctx.translate(margin,margin);ctx.drawImage(paper,0,0);drawPlacement(ctx,mirror,paperPixels,paperMm);ctx.restore()
 ctx.strokeStyle='#a2a7b0';ctx.fillStyle='#465266';ctx.font='10px monospace';ctx.textAlign='center'
 for(const mark of rulerMarks(paperMm,paperPixels)){
  const x=margin+mark.pixel
  ctx.beginPath();ctx.moveTo(x,margin-9);ctx.lineTo(x,margin-3);ctx.stroke()
  ctx.fillText(String(mark.mm),x,margin-16)
 }
 ctx.textAlign='left';ctx.fillText('420 × 420 mm / '+(mirror.kind==='cone'?'CONE':'CYLINDER')+' R'+mirror.radius+' H'+mirror.height+' / EYE '+view.height+' mm',margin,exportSide-17)
 return canvas
}
export async function downloadPng(canvas:HTMLCanvasElement) {
 const blob=await new Promise<Blob>((resolve,reject)=>canvas.toBlob(value=>value?resolve(value):reject(Error('图像生成失败')),'image/png'))
 const scaled=await withPhysicalScale(blob,paperPixels/paperMm*1000)
 const url=URL.createObjectURL(scaled),link=document.createElement('a')
 link.href=url;link.download='镜中图室-420mm.png';link.click()
 setTimeout(()=>URL.revokeObjectURL(url),1000)
}
