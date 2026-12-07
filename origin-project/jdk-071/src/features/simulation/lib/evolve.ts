import type {Frame,Pendulum,Platform} from '../../../shared/document'
import {acceleration,coupling} from '../../platform'
import {rate} from '../../pendulums'
import {dt} from '../model/clock'
export function evolve(frame:Frame,pendulums:Pendulum[],platform:Platform):Frame {
  const forces=frame.rotors.map(r=>{
    const pendulum=pendulums.find(p=>p.id===r.id)!
    const omega=rate(pendulum.bpm)
    const amplitudeSquared=r.angle**2+(r.velocity/omega)**2
    const drive=.6*(1-amplitudeSquared/.43**2)
    return -(omega**2)*Math.sin(r.angle)+drive*r.velocity
  })
  const ax=acceleration(platform,frame,frame.rotors,forces)
  const vx=frame.vx+ax*dt
  const rotors=frame.rotors.map((r,index)=>{
    const velocity=r.velocity+(forces[index]+coupling(ax,r.angle))*dt
    return {...r,velocity,angle:r.angle+velocity*dt}
  })
  return {time:frame.time+dt,x:frame.x+vx*dt,vx,rotors}
}
