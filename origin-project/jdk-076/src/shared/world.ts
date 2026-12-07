export interface Point {x:number;y:number;z:number;w:number}
export type Axis=keyof Point
export interface Move {axis:Axis;direction:-1|1}
export interface Station {position:Point;name:string;color:string}
export interface World {
  player:Point
  cargo:Point
  holding:boolean
  plates:boolean[]
  done:boolean
}
export interface Entry {
  frame:World
  event:string
  accepted:boolean
  axis:Axis|null
}
export function equal(a:Point,b:Point) {
  return a.x===b.x&&a.y===b.y&&a.z===b.z&&a.w===b.w
}
export function shifted(point:Point,move:Move) {
  return {...point,[move.axis]:point[move.axis]+move.direction}
}
