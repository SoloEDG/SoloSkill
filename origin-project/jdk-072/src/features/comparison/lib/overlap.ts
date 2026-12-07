import type {Pair,Timber} from '../../../shared/document'
import {ringYear} from '../../samples'
export function compare(a:Timber,b:Timber):Pair {
  const mean=(s:Timber)=>s.rings.filter(r=>!r.damage).reduce((sum,r)=>sum+r.width,0)/s.rings.filter(r=>!r.damage).length
  const ma=mean(a),mb=mean(b)
  const lookup=new Map(b.rings.map((ring,i)=>[ringYear(b,i),ring]))
  const deltas=a.rings.flatMap((ring,i)=>{
    const year=ringYear(a,i),peer=lookup.get(year)
    return !ring.damage&&peer&&!peer.damage?[{year,error:Math.abs(ring.width/ma-peer.width/mb)}]:[]
  })
  const error=deltas.reduce((sum,d)=>sum+d.error,0)/Math.max(1,deltas.length)
  return {a:a.id,b:b.id,count:deltas.length,score:deltas.length>=5?Math.max(0,1-error):null,conflicts:deltas.filter(d=>d.error>.45).map(d=>d.year)}
}
export function allPairs(samples:Timber[]) {
  return samples.flatMap((sample,i)=>samples.slice(i+1).map(peer=>compare(sample,peer)))
}
