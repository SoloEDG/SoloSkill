import type {Crystal} from '../../../shared/document'
import {cells} from '../../nucleus'
export function metrics(crystal:Crystal) {
  let count=0,reach=0,boundary=false
  crystal.frozen.forEach((value,id)=>{
    if(!value)return
    count++
    const {q,r,edge}=cells[id]
    reach=Math.max(reach,Math.sqrt(q*q+q*r+r*r))
    boundary ||=edge
  })
  return {count,reach,boundary}
}
