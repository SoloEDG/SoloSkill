import {paperPixels,type Mapping} from '../../../shared/document'
export function renderPreview(mapping:Mapping,paper:HTMLCanvasElement) {
 const canvas=document.createElement('canvas');canvas.width=mapping.width;canvas.height=mapping.height
 const ctx=canvas.getContext('2d')!
 ctx.fillStyle='#e8edf0';ctx.fillRect(0,0,canvas.width,canvas.height)
 const output=ctx.getImageData(0,0,canvas.width,canvas.height)
 const source=paper.getContext('2d')!.getImageData(0,0,paperPixels,paperPixels).data
 for(const cell of mapping.cells){
  const i=(cell.y*mapping.width+cell.x)*4
  const tint=Math.round(142+70*cell.x/mapping.width)
  output.data[i]=tint;output.data[i+1]=tint+7;output.data[i+2]=Math.min(255,tint+15);output.data[i+3]=255
  if(cell.valid){
   const j=(Math.floor(cell.py)*paperPixels+Math.floor(cell.px))*4
   output.data[i]=source[j];output.data[i+1]=source[j+1];output.data[i+2]=source[j+2]
  }
 }
 ctx.putImageData(output,0,0)
 return canvas
}
