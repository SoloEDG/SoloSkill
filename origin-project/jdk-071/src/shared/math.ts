export const tau=2*Math.PI
export function wrapPhase(value:number) {
  return ((value+Math.PI)%tau+tau)%tau-Math.PI
}
