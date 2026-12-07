import type {Crystal,Environment,Seed} from '../../../shared/document'
import {cells} from '../../nucleus'
import {attachment} from '../../environment'

export function evolve(state:Crystal,environment:Environment,seed:Seed):Crystal {
  const vapor=new Float32Array(cells.length)
  const deposit=state.deposit.slice()
  const frozen=state.frozen.slice()
  const birth=state.birth.slice()
  cells.forEach((cell,id)=>{
    if(state.frozen[id]) return
    if(cell.edge) {vapor[id]=environment.humidity/100;return}
    const neighbors=cell.neighbors
    let sum=0,contacts=0
    for(const other of neighbors) {
      sum+=state.vapor[other]
      contacts+=state.frozen[other]
    }
    const diffused=state.vapor[id]+.19*(sum/neighbors.length-state.vapor[id])
    const rate=contacts>0?attachment(cell.q,cell.r,environment,seed)*.11*(contacts>=3?1.7:1):0
    const absorbed=diffused*Math.min(.35,rate)
    vapor[id]=diffused-absorbed
    deposit[id]+=absorbed
    if(deposit[id]>=.65) {
      frozen[id]=1
      birth[id]=state.tick+1
      vapor[id]=0
    }
  })
  return {tick:state.tick+1,vapor,deposit,frozen,birth}
}
