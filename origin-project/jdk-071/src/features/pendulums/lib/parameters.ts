import type {Pendulum,Rotor} from '../../../shared/document'
export const rate=(bpm:number)=>Math.PI*bpm/60
export function createRotor(pendulum:Pendulum):Rotor {
  const phase=pendulum.phase*Math.PI/180
  return {id:pendulum.id,angle:.43*Math.cos(phase),velocity:-.43*rate(pendulum.bpm)*Math.sin(phase)}
}
