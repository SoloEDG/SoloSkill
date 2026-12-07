import type {Timber} from '../../../shared/document'
import {compare} from '../lib/overlap'
export function candidates(samples:Timber[],selected:Timber) {
  if(selected.fixed)return []
  const others=samples.filter(s=>s.id!==selected.id)
  return Array.from({length:39},(_,index)=>1170+index).map(start=>{
    const probe={...selected,start}
    const pairs=others.map(other=>compare(probe,other)).filter(pair=>pair.score!==null)
    const weight=pairs.reduce((sum,p)=>sum+p.count,0)
    return {start,weight,score:weight?pairs.reduce((sum,p)=>sum+p.score!*p.count,0)/weight:0}
  }).filter(candidate=>candidate.weight>=8).sort((a,b)=>b.score-a.score).slice(0,3)
}
