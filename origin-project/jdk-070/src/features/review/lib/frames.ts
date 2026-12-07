import type {Pose,Route,RouteStep} from '../../../shared/document'
export function replayFrame(route:Route,index:number,depot:Pose) {
  const history=route.history.slice(0,index)
  const frame=history.at(-1)
  return {pose:frame?.to??depot,delivered:frame?.delivered??[],spent:frame?.spent??0,history}
}
export function seamEvents(history:RouteStep[]) {
  return history.flatMap((step,index)=>step.seam?[{index:index+1,step}]:[])
}
