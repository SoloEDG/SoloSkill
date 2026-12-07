import type {Archive,Pair,Timber} from '../../../shared/document'
export function signature(samples:Timber[]) {
  return JSON.stringify(samples)
}
export function snapshot(samples:Timber[],pairs:Pair[],verdict:string,index:number):Archive {
  return {id:index,time:new Date().toLocaleTimeString('zh-CN',{hour12:false}),signature:signature(samples),samples:structuredClone(samples),pairs:structuredClone(pairs),verdict}
}
