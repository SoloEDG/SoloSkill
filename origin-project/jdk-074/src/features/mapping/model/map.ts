import {paperMm,paperPixels,type Mapping,type Mirror,type Viewpoint,type RayCell} from '../../../shared/document'
import {trace} from '../lib/trace'
import {designWindow} from '../lib/window'
export function buildMapping(mirror:Mirror,view:Viewpoint):Mapping {
 const width=440,height=330,cells:RayCell[]=[]
 let valid=0,total=0
 for(let y=0;y<height;y++)for(let x=0;x<width;x++){
  const hit=trace(x+.5,y+.5,width,height,mirror,view)
  if(!hit)continue
  const p=hit.paper
  const px=p?(p.x/paperMm+.5)*paperPixels:-1
  const py=p?(p.y/paperMm+.5)*paperPixels:-1
  const inside=!!p&&px>=0&&px<paperPixels&&py>=0&&py<paperPixels
  cells.push({x,y,px,py,valid:inside})
  total++
  if(inside)valid++
 }
 return {width,height,cells,bounds:designWindow(cells,width,height),coverage:total?valid/total:0}
}
