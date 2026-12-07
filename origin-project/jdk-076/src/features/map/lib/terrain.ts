import type {Point} from '../../../shared/world'
import {width,depth,floors,slices} from '../model/level'
export function passable({x,y,z,w}:Point) {
  if(x<0||y<0||z<0||w<0||x>=width||y>=depth||z>=floors||w>=slices)return false
  if(z===1)return w<2&&x>=1&&x<=3&&y>=1&&y<=3
  if(w===0)return x<=2 || (x===3&&y===3)
  if(w===1)return x>=1&&x<=4&&(y>=1&&y<=3)&&!(x===2&&y===1)
  return (x===3&&y>=1&&y<=3)||(x>=4&&y===2)
}
export function allCells(w:number) {
  const points:Point[]=[]
  for(let z=0;z<floors;z++)for(let y=0;y<depth;y++)for(let x=0;x<width;x++){
    const cell={x,y,z,w}
    if(passable(cell))points.push(cell)
  }
  return points
}
