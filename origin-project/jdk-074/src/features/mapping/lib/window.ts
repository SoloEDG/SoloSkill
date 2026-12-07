import type {RayCell} from '../../../shared/document'
export function designWindow(cells:RayCell[],width:number,height:number) {
 const valid=new Uint8Array(width*height)
 for(const cell of cells) if(cell.valid)valid[cell.y*width+cell.x]=1
 const sizes=new Uint16Array(width*height)
 let side=0,right=0,bottom=0
 for(let y=1;y<height;y++)for(let x=1;x<width;x++){
  const i=y*width+x
  if(!valid[i])continue
  const square=1+Math.min(sizes[i-1],sizes[i-width],sizes[i-width-1])
  sizes[i]=square
  if(square>side){side=square;right=x;bottom=y}
 }
 const trim=Math.min(3,Math.floor(side/10))
 return {left:right-side+1+trim,top:bottom-side+1+trim,right:right-trim,bottom:bottom-trim}
}
