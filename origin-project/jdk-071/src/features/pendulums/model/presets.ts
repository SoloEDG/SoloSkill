import type {Pendulum} from '../../../shared/document'
export const defaults:Pendulum[]=[
  {id:1,color:'#8c32a7',bpm:108,phase:0}, {id:2,color:'#157465',bpm:110,phase:125}, {id:3,color:'#b55326',bpm:112,phase:-110}
]
export const colors=['#8c32a7','#157465','#b55326','#2669b0','#9a354b']
export function newPendulum(id:number,count:number):Pendulum {
  return {id,color:colors[(id-1)%colors.length],bpm:110,phase:40*count}
}
