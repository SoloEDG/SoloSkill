import type {Sample} from '../../../shared/document'
import {wrapPhase} from '../../../shared/math'
export function classify(samples:Sample[],ids:number[]) {
  if(ids.length<2) return '等待更多节拍器'
  const recent=samples.slice(-90)
  if(recent.length<90||recent.some(sample=>ids.some(id=>sample.phases[id]===undefined))) return '积累 3 秒相位'
  const [first,...rest]=ids
  const diffs=rest.map(id=>recent.map(s=>wrapPhase(s.phases[id]-s.phases[first])))
  const allNear=(values:number[],target:number)=>values.filter(value=>Math.abs(wrapPhase(value-target))<.46).length>=values.length*.85
  if(diffs.every(series=>allNear(series,0))) return '同相同步'
  if(diffs.every(series=>allNear(series,0)||allNear(series,Math.PI))&&diffs.some(series=>allNear(series,Math.PI))) return '反相锁定'
  const coherent=diffs.every(series=>Math.hypot(series.reduce((sum,value)=>sum+Math.sin(value),0),series.reduce((sum,value)=>sum+Math.cos(value),0))/series.length>.98)
  return coherent?'相差稳定':'相位漂移'
}
