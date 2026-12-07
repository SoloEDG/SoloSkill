import type {Flight,Weather} from '../../../shared/document'
import {flightSpeed} from '../model/weather'

export function flightPlan(bearing:number,distance:number,weather:Weather):Flight {
  const alongWind=weather.strength*Math.cos((bearing-weather.direction)*Math.PI/180)
  const durationFor=(wind:number)=>Math.ceil(distance/(flightSpeed*(1+wind*.45)))
  const outward=durationFor(alongWind)
  const returnDuration=durationFor(-alongWind)
  const duration=outward+2+returnDuration
  const cost=Math.ceil(2+(outward+returnDuration)*.6)
  return {bearing,distance,elapsed:0,duration,outward,cost,weather:{...weather},flowerId:null,collected:0,phase:'out'}
}
