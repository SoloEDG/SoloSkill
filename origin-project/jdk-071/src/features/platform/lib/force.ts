import type {Frame,Platform,Rotor} from '../../../shared/document'
import {rotorMass,rodLength} from '../model/defaults'
export function acceleration(platform:Platform,frame:Frame,rotors:Rotor[],angularForces:number[]) {
  let mass = platform.mass
  let force = -platform.friction*frame.vx-platform.spring*frame.x
  for (let index=0;index<rotors.length;index++) {
    const {angle,velocity}=rotors[index]
    const cos=Math.cos(angle)
    mass+=rotorMass*(1-cos*cos)
    force+=rotorMass*rodLength*(Math.sin(angle)*velocity**2-cos*angularForces[index])
  }
  return force/mass
}
export function coupling(xAcceleration:number,angle:number) {
  return -xAcceleration*Math.cos(angle)/rodLength
}
