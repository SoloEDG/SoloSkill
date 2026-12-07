import {paperPixels,type Mapping,type RayCell} from '../../../shared/document'
function rasterTriangle(a:RayCell,b:RayCell,c:RayCell,texture:ImageData,output:ImageData,bounds:Mapping['bounds']) {
 const denominator=(b.py-c.py)*(a.px-c.px)+(c.px-b.px)*(a.py-c.py)
 if(Math.abs(denominator)<1e-8)return
 const minX=Math.max(0,Math.floor(Math.min(a.px,b.px,c.px)))
 const minY=Math.max(0,Math.floor(Math.min(a.py,b.py,c.py)))
 const maxX=Math.min(output.width-1,Math.ceil(Math.max(a.px,b.px,c.px)))
 const maxY=Math.min(output.height-1,Math.ceil(Math.max(a.py,b.py,c.py)))
 const side=Math.max(1,bounds.right-bounds.left)
 for(let y=minY;y<=maxY;y++)for(let x=minX;x<=maxX;x++){
  const u=((b.py-c.py)*(x+.5-c.px)+(c.px-b.px)*(y+.5-c.py))/denominator
  const v=((c.py-a.py)*(x+.5-c.px)+(a.px-c.px)*(y+.5-c.py))/denominator
  const w=1-u-v
  if(u<-.0001||v<-.0001||w<-.0001)continue
  const tx=Math.min(texture.width-1,Math.max(0,Math.floor((u*a.x+v*b.x+w*c.x-bounds.left)/side*texture.width)))
  const ty=Math.min(texture.height-1,Math.max(0,Math.floor((u*a.y+v*b.y+w*c.y-bounds.top)/side*texture.height)))
  const from=(ty*texture.width+tx)*4,to=(y*output.width+x)*4
  output.data[to]=texture.data[from]
  output.data[to+1]=texture.data[from+1]
  output.data[to+2]=texture.data[from+2]
 }
}
export function makePaper(mapping:Mapping,source:HTMLCanvasElement) {
 const paper=document.createElement('canvas')
 paper.width=paperPixels;paper.height=paperPixels
 const ctx=paper.getContext('2d')!
 ctx.fillStyle='#fffef8';ctx.fillRect(0,0,paperPixels,paperPixels)
 const output=ctx.getImageData(0,0,paperPixels,paperPixels)
 const texture=source.getContext('2d')!.getImageData(0,0,source.width,source.height)
 const {left,right,top,bottom}=mapping.bounds
 const byPosition=new Map(mapping.cells.filter(cell=>cell.valid).map(cell=>[cell.y*mapping.width+cell.x,cell]))
 // Interpolate the source through connected ray samples onto the physical sheet.
 for(let y=top;y<bottom;y++)for(let x=left;x<right;x++){
  const i=y*mapping.width+x
  const a=byPosition.get(i),b=byPosition.get(i+1)
  const c=byPosition.get(i+mapping.width),d=byPosition.get(i+mapping.width+1)
  if(!a||!b||!c||!d)continue
  rasterTriangle(a,b,c,texture,output,mapping.bounds)
  rasterTriangle(b,d,c,texture,output,mapping.bounds)
 }
 ctx.putImageData(output,0,0)
 return paper
}
