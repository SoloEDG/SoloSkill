import type {Point,Station,World} from '../../../shared/world'
export const width=6
export const depth=5
export const floors=2
export const slices=3
export const start:Point={x:0,y:2,z:0,w:0}
export const pickup:Point={x:1,y:2,z:0,w:0}
export const gate:Point={x:4,y:2,z:0,w:2}
export const destination:Point={x:5,y:2,z:0,w:2}
export const plates:Station[]=[
  {name:'青色触点',position:{x:2,y:1,z:1,w:0},color:'#88f2df'},
  {name:'紫色触点',position:{x:3,y:3,z:0,w:1},color:'#d6b6fe'}
]
export function newWorld():World {
  return {player:start,cargo:pickup,holding:false,plates:plates.map(()=>false),done:false}
}
