import type {Frame,Pendulum,Sample} from '../../../shared/document'
import {rate} from '../../pendulums'
export function sample(frame:Frame,pendulums:Pendulum[]):Sample {
  return {time:frame.time,x:frame.x,phases:Object.fromEntries(frame.rotors.map(r=>{
    const omega=rate(pendulums.find(p=>p.id===r.id)!.bpm)
    return [r.id,Math.atan2(-r.velocity/omega,r.angle)]
  }))}
}
