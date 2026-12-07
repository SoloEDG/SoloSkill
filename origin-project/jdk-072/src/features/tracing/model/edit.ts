import type {Timber} from '../../../shared/document'
import {clamp} from '../../../shared/numbers'
export function markDamage(sample:Timber,index:number):Timber {
  return {...sample,rings:sample.rings.map((ring,i)=>i===index?{...ring,damage:!ring.damage}:ring)}
}
export function setWidth(sample:Timber,index:number,width:number):Timber {
  return {...sample,rings:sample.rings.map((ring,i)=>i===index?{...ring,width:clamp(width,.4,6)}:ring)}
}
export function toggleMissing(sample:Timber,index:number):Timber {
  if(sample.fixed||index===sample.rings.length-1) return sample
  return {...sample,missingAfter:sample.missingAfter.includes(index)?sample.missingAfter.filter(i=>i!==index):[...sample.missingAfter,index].sort((a,b)=>a-b)}
}
