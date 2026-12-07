import type {Dance} from '../../../shared/document'
import {normalize} from '../../../shared/geometry'
export function decode(dance:Dance) {
  return {bearing:normalize(dance.angle+dance.sun),distance:dance.duration*500}
}
export function wagglePoint(progress:number) {
  if(progress<.4) return {x:0,y:45-progress*225,heading:0}
  const turn=(progress-.4)/.6*Math.PI*2
  return {x:Math.sin(turn)*43,y:-Math.cos(turn)*45,heading:turn}
}
