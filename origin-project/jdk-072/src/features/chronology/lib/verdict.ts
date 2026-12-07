import type {Pair,Timber} from '../../../shared/document'
export function judge(samples:Timber[],pairs:Pair[]) {
  const connected=new Set(samples.filter(s=>s.fixed).map(s=>s.id))
  for(let pass=0;pass<samples.length;pass++)for(const pair of pairs){
    if(pair.count>=5&&pair.score!==null&&pair.score>=.9&&!pair.conflicts.length){
      if(connected.has(pair.a))connected.add(pair.b)
      if(connected.has(pair.b))connected.add(pair.a)
    }
  }
  const disputed=pairs.some(pair=>pair.count>=5 && pair.conflicts.length>0)
  return connected.size===samples.length&&!disputed?'连续年代已交叉验证':'继续比对 · 有样本尚未接入锚点'
}
