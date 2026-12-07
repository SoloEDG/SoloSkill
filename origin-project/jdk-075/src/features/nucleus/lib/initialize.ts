import type {Crystal,Seed} from '../../../shared/document'
import {cells,center} from '../model/lattice'
export function initialize(seed:Seed,humidity:number):Crystal {
  const frozen=new Uint8Array(cells.length)
  frozen[center]=1
  const initial=seed.shape==='hexagon'
    ? cells[center].neighbors
    : cells.map((c,id)=>({c,id})).filter(({c})=>c.q===0&&Math.abs(c.r)<=2).map(({id})=>id)
  for(const id of initial) frozen[id]=1
  return {
    tick:0,
    frozen,
    vapor:Float32Array.from(cells,(_,id)=>frozen[id]?0:humidity/100),
    deposit:new Float32Array(cells.length),
    birth:new Uint16Array(cells.length)
  }
}
