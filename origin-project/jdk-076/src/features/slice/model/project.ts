import type {Point} from '../../../shared/world'
export interface Projected {x:number;y:number}
export function project(point:Point,angle:number):Projected {
  const x=point.x-2.5
  const y=point.y-2
  const horizontal=x*Math.cos(angle)-y*Math.sin(angle)
  const depth=x*Math.sin(angle)+y*Math.cos(angle)
  return {x:368+horizontal*77,y:218+depth*32-point.z*76}
}
export function depthOrder(point:Point,angle:number) {
  return (point.x-2.5)*Math.sin(angle)+(point.y-2)*Math.cos(angle)+point.z*8
}
